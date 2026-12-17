import time
from datetime import UTC, datetime

from bson import ObjectId

from app.core.constants import RunStage
from app.core.llm_client import (
    detect_claim_contradictions,
    extract_claims_from_chunks,
    plan_subtopics,
    synthesize_structured_report,
)
from app.retrieval.vector_store import search_workspace_chunks
from app.schemas.research import (
    DetectedContradiction,
    ExtractedClaim,
    StructuredResearchReport,
)
from app.workflows.state import ResearchState
from app.workflows.verifier import verify_claims_and_report


def make_research_nodes(db):
    """Build LangGraph node callables bound to the active database handle."""

    async def _mark_stage(state: ResearchState, stage: RunStage):
        if not state.get("run_id"):
            return
        await db["researchRuns"].update_one(
            {"_id": ObjectId(state["run_id"]), "organizationId": state["organization_id"]},
            {
                "$set": {
                    "status": stage.value,
                    "currentStage": stage.value,
                    "updatedAt": datetime.now(UTC),
                }
            },
        )

    async def decompose_question(state: ResearchState) -> dict:
        """Stage 1: Decompose research question into subtopics and retrieval queries."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.DECOMPOSING)

        plan, tokens = await plan_subtopics(
            state["question"],
            use_llm=state.get("use_llm", True),
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.DECOMPOSING.value] = elapsed

        if state.get("run_id"):
            await db["researchRuns"].update_one(
                {"_id": ObjectId(state["run_id"]), "organizationId": state["organization_id"]},
                {"$set": {"subtopics": plan.subtopics, "stageTimingsMs": timings}},
            )

        return {
            "subtopics": plan.subtopics,
            "search_queries": plan.search_queries,
            "tokens_used": state.get("tokens_used", 0) + tokens,
            "stage_timings_ms": timings,
        }

    async def retrieve_evidence(state: ResearchState) -> dict:
        """Stage 2: Retrieve diverse cross-source chunks via Atlas Vector Search + MMR."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.RETRIEVING)

        queries = state.get("search_queries") or [state["question"]]
        top_k = state.get("top_k_per_subtopic", 6)
        lambda_mult = state.get("lambda_mult", 0.65)

        merged: dict[str, dict] = {}
        for query in queries[:4]:
            hits, _ = await search_workspace_chunks(
                db,
                organization_id=state["organization_id"],
                workspace_id=state["workspace_id"],
                query_text=query,
                top_k=top_k,
                lambda_mult=lambda_mult,
                max_per_source=3,
            )
            for hit in hits:
                cid = hit["chunk_id"]
                if cid not in merged or hit["score"] > merged[cid]["score"]:
                    merged[cid] = hit

        chunks = sorted(merged.values(), key=lambda c: c["score"], reverse=True)[:18]
        source_docs = (
            await db["sources"]
            .find(
                {
                    "organizationId": state["organization_id"],
                    "workspaceId": state["workspace_id"],
                }
            )
            .to_list(length=300)
        )
        source_map = {str(doc["_id"]): doc for doc in source_docs}

        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.RETRIEVING.value] = elapsed

        return {
            "retrieved_chunks": chunks,
            "source_map": source_map,
            "stage_timings_ms": timings,
        }

    async def extract_claims(state: ResearchState) -> dict:
        """Stage 3: Extract atomic evidence claims with exact chunk citations."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.EXTRACTING)

        batch, tokens = await extract_claims_from_chunks(
            question=state["question"],
            subtopics=state.get("subtopics", []),
            chunks=state.get("retrieved_chunks", []),
            use_llm=state.get("use_llm", True),
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.EXTRACTING.value] = elapsed

        return {
            "extracted_claims": [c.model_dump() for c in batch.claims],
            "tokens_used": state.get("tokens_used", 0) + tokens,
            "stage_timings_ms": timings,
        }

    async def detect_contradictions(state: ResearchState) -> dict:
        """Stage 4: Compare extracted claims across sources to flag conflicts."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.COMPARING)

        claims = [ExtractedClaim(**c) for c in state.get("extracted_claims", [])]
        batch, tokens = await detect_claim_contradictions(
            claims,
            use_llm=state.get("use_llm", True),
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.COMPARING.value] = elapsed

        return {
            "contradictions": [item.model_dump() for item in batch.contradictions],
            "tokens_used": state.get("tokens_used", 0) + tokens,
            "stage_timings_ms": timings,
        }

    async def synthesize_report(state: ResearchState) -> dict:
        """Stage 5: Synthesize a structured multi-section research report."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.SYNTHESIZING)

        claims = [ExtractedClaim(**c) for c in state.get("extracted_claims", [])]
        contradictions = [DetectedContradiction(**d) for d in state.get("contradictions", [])]

        report, tokens = await synthesize_structured_report(
            question=state["question"],
            subtopics=state.get("subtopics", []),
            claims=claims,
            contradictions=contradictions,
            source_map=state.get("source_map", {}),
            use_llm=state.get("use_llm", True),
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.SYNTHESIZING.value] = elapsed

        return {
            "draft_report": report.model_dump(),
            "tokens_used": state.get("tokens_used", 0) + tokens,
            "stage_timings_ms": timings,
        }

    async def verify_citations(state: ResearchState) -> dict:
        """Stage 6: Deterministically verify claim quotes and strip unsupported assertions."""
        t0 = time.perf_counter()
        await _mark_stage(state, RunStage.VALIDATING)

        claims = [ExtractedClaim(**c) for c in state.get("extracted_claims", [])]
        report = StructuredResearchReport(**state["draft_report"])

        claim_verified, verified_sections, audit, coverage_score = verify_claims_and_report(
            claims=claims,
            report=report,
            retrieved_chunks=state.get("retrieved_chunks", []),
            source_map=state.get("source_map", {}),
            subtopics=state.get("subtopics", []),
        )

        updated_claims = []
        for c_dict, valid in zip(state.get("extracted_claims", []), claim_verified, strict=True):
            updated_claims.append({**c_dict, "verified_citation": valid})

        elapsed = int((time.perf_counter() - t0) * 1000)
        timings = dict(state.get("stage_timings_ms") or {})
        timings[RunStage.VALIDATING.value] = elapsed

        return {
            "extracted_claims": updated_claims,
            "verified_sections": verified_sections,
            "citation_audit": audit,
            "coverage_score": coverage_score,
            "stage_timings_ms": timings,
        }

    return {
        "decompose_question": decompose_question,
        "retrieve_evidence": retrieve_evidence,
        "extract_claims": extract_claims,
        "detect_contradictions": detect_contradictions,
        "synthesize_report": synthesize_report,
        "verify_citations": verify_citations,
    }
