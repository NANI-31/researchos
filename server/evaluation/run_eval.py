import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from bson import ObjectId

from app.core.config import settings
from app.core.constants import SourceStatus
from app.ingestion.credibility import (
    classify_source_credibility,
    compute_freshness_status,
)
from app.ingestion.pipeline import run_source_ingestion
from app.retrieval.vector_store import search_workspace_chunks
from app.schemas.research import (
    ExtractedClaim,
    ReportAssertion,
    ReportSectionOut,
    StructuredResearchReport,
)
from app.services.research_runner import execute_research_run
from app.workflows.verifier import verify_claims_and_report
from evaluation.in_memory_db import InMemoryDatabase
from evaluation.metrics import compute_research_eval_metrics


async def _seed_corpus_sources(
    db: InMemoryDatabase,
    org_id: str,
    ws_id: str,
    actor_id: str,
    corpus_by_key: dict[str, dict],
    source_keys: list[str],
) -> dict[str, str]:
    """Ingest selected corpus papers into an isolated evaluation workspace."""
    key_to_source_id: dict[str, str] = {}
    now = datetime.now(UTC)

    for key in source_keys:
        paper = corpus_by_key[key]
        tier, score = classify_source_credibility(
            paper["source_type"], url=paper.get("url"), venue=paper.get("venue")
        )
        freshness = compute_freshness_status(
            paper.get("published_at"), freshness_window_days=365, source_type=paper["source_type"]
        )
        src_oid = ObjectId()
        src_id = str(src_oid)
        task_oid = ObjectId()

        await db["sources"].insert_one(
            {
                "_id": src_oid,
                "organizationId": org_id,
                "workspaceId": ws_id,
                "title": paper["title"],
                "sourceType": paper["source_type"],
                "externalId": paper["external_id"],
                "authors": paper["authors"],
                "venue": paper.get("venue"),
                "publishedAt": paper.get("published_at"),
                "fetchedAt": now,
                "url": paper.get("url"),
                "storageKey": None,
                "reliabilityTier": tier.value,
                "reliabilityScore": score,
                "freshnessStatus": freshness.value,
                "status": SourceStatus.QUEUED.value,
                "chunkCount": 0,
                "errorMessage": None,
                "createdBy": actor_id,
                "createdAt": now,
                "updatedAt": now,
            }
        )
        await db["ingestionTasks"].insert_one(
            {
                "_id": task_oid,
                "organizationId": org_id,
                "workspaceId": ws_id,
                "sourceId": src_id,
                "status": "queued",
                "progressPct": 0,
                "errorMessage": None,
                "createdAt": now,
                "updatedAt": now,
            }
        )
        await run_source_ingestion(
            db,
            org_id,
            ws_id,
            src_id,
            str(task_oid),
            actor_id,
            raw_text=paper["text"],
            section_label=paper.get("venue") or "Eval Corpus",
        )
        key_to_source_id[key] = src_id

    return key_to_source_id


async def _evaluate_scenario(
    scenario: dict,
    corpus_by_key: dict[str, dict],
    use_llm: bool,
) -> dict:
    """Run one evaluation scenario end-to-end and return pass/fail metrics."""
    db = InMemoryDatabase()
    org_id = str(ObjectId())
    ws_oid = ObjectId()
    ws_id = str(ws_oid)
    actor_id = str(ObjectId())
    now = datetime.now(UTC)

    await db["workspaces"].insert_one(
        {
            "_id": ws_oid,
            "organizationId": org_id,
            "title": f"Eval: {scenario['id']}",
            "researchQuestion": scenario["question"],
            "domain": "AI Engineering",
            "freshnessWindowDays": 365,
            "status": "active",
            "sourceCount": 0,
            "latestReportVersion": 0,
            "createdBy": actor_id,
            "createdAt": now,
            "updatedAt": now,
        }
    )

    key_to_id = await _seed_corpus_sources(
        db, org_id, ws_id, actor_id, corpus_by_key, scenario["source_keys"]
    )
    id_to_key = {v: k for k, v in key_to_id.items()}

    t0 = time.perf_counter()

    # 1. Measure Retrieval Recall@K & Source Diversity
    hits, _ = await search_workspace_chunks(
        db,
        organization_id=org_id,
        workspace_id=ws_id,
        query_text=scenario["question"],
        top_k=6,
        max_per_source=2,
    )
    retrieved_keys = {id_to_key.get(h["source_id"]) for h in hits}
    expected_keys = set(scenario.get("expected_source_keys", []))
    recall_at_k = (
        len(retrieved_keys & expected_keys) / len(expected_keys) if expected_keys else 1.0
    )
    unique_sources = len({h["source_id"] for h in hits})

    # 2. Special deterministic hallucination-rejection scenario
    if scenario.get("expect_dropped_unsupported"):
        chunk_doc = await db["sourceChunks"].find_one(
            {"organizationId": org_id, "workspaceId": ws_id}
        )
        claims = [
            ExtractedClaim(
                subtopic="Verification",
                claim_text="Quote verification catches fabricated citations.",
                polarity="supports",
                confidence=0.9,
                source_id=chunk_doc["sourceId"],
                chunk_id=str(chunk_doc["_id"]),
                page_or_section=chunk_doc["pageOrSection"],
                verbatim_quote="catches 100% of fabricated citation indices",
            ),
            ExtractedClaim(
                subtopic="Verification",
                claim_text="Fabricated metric from non-existent source.",
                polarity="supports",
                confidence=0.8,
                source_id="fake_source",
                chunk_id="fake_chunk",
                page_or_section="Page 99",
                verbatim_quote="This quote was invented by an ungrounded model.",
            ),
        ]
        report = StructuredResearchReport(
            title="Citation Guard Check",
            executive_summary="Checks unsupported assertion pruning.",
            sections=[
                ReportSectionOut(
                    heading="Verification",
                    assertions=[
                        ReportAssertion(statement="Grounded claim.", supporting_claim_indices=[0]),
                        ReportAssertion(statement="Fabricated claim.", supporting_claim_indices=[1]),
                    ],
                )
            ],
        )
        c_flags, _, audit, _ = verify_claims_and_report(
            claims=claims,
            report=report,
            retrieved_chunks=[
                {
                    "source_id": chunk_doc["sourceId"],
                    "chunk_id": str(chunk_doc["_id"]),
                    "text": chunk_doc["text"],
                }
            ],
            source_map={chunk_doc["sourceId"]: {"title": "Eval Source"}},
            subtopics=["Verification"],
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)
        passed = (
            c_flags == [True, False]
            and audit["verified_count"] == 1
            and audit["dropped_unsupported_count"] == 1
        )
        return {
            "id": scenario["id"],
            "category": scenario["category"],
            "passed": passed,
            "recall_at_k": recall_at_k,
            "unique_sources_retrieved": unique_sources,
            "citation_precision": audit["citation_precision"],
            "claim_faithfulness": 1.0,
            "expect_contradiction": False,
            "contradictions_detected": 0,
            "latency_ms": latency_ms,
        }

    # 3. Full 6-stage LangGraph synthesis run
    run_oid = ObjectId()
    run_id = str(run_oid)
    await db["researchRuns"].insert_one(
        {
            "_id": run_oid,
            "organizationId": org_id,
            "workspaceId": ws_id,
            "question": scenario["question"],
            "status": "queued",
            "currentStage": "queued",
            "subtopics": [],
            "coverageScore": 0.0,
            "sourceIdsUsed": [],
            "stageTimingsMs": {},
            "tokensUsed": 0,
            "reportId": None,
            "errorMessage": None,
            "createdBy": actor_id,
            "createdAt": now,
            "updatedAt": now,
        }
    )

    await execute_research_run(
        db=db,
        organization_id=org_id,
        workspace_id=ws_id,
        run_id=run_id,
        actor_id=actor_id,
        question=scenario["question"],
        use_llm=use_llm,
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)

    run_doc = await db["researchRuns"].find_one({"_id": run_oid, "organizationId": org_id})
    claims_docs = await db["evidenceClaims"].find(
        {"organizationId": org_id, "runId": run_id}
    ).to_list(length=100)
    conflict_docs = await db["contradictions"].find(
        {"organizationId": org_id, "runId": run_id}
    ).to_list(length=50)
    version_doc = await db["reportVersions"].find_one(
        {"organizationId": org_id, "runId": run_id}
    )

    verified_claims = sum(1 for c in claims_docs if c.get("verifiedCitation"))
    claim_faithfulness = (verified_claims / len(claims_docs)) if claims_docs else 0.0
    cit_audit = (version_doc or {}).get("citationAudit", {})
    citation_precision = float(cit_audit.get("citation_precision", 0.0))

    expect_conflict = scenario.get("expect_contradiction")
    conflicts_count = len(conflict_docs)
    stale_ok = True
    if scenario.get("expect_stale_warning"):
        notes = " ".join((version_doc or {}).get("uncertaintyNotes", [])).lower()
        stale_ok = "stale" in notes

    conflict_ok = True
    if expect_conflict is True:
        conflict_ok = conflicts_count >= 1
    elif expect_conflict is False:
        conflict_ok = conflicts_count == 0

    passed = (
        run_doc["status"] == "completed"
        and unique_sources >= scenario.get("min_unique_sources", 1)
        and recall_at_k >= 0.5
        and citation_precision == 1.0
        and claim_faithfulness == 1.0
        and conflict_ok
        and stale_ok
    )

    return {
        "id": scenario["id"],
        "category": scenario["category"],
        "passed": passed,
        "recall_at_k": round(recall_at_k, 4),
        "unique_sources_retrieved": unique_sources,
        "citation_precision": citation_precision,
        "claim_faithfulness": round(claim_faithfulness, 4),
        "expect_contradiction": expect_conflict,
        "contradictions_detected": conflicts_count,
        "latency_ms": latency_ms,
    }


async def main_async(mode: str) -> int:
    """Load golden scenarios and run ResearchOS evaluation in offline or live mode."""
    use_llm = mode == "live"
    if mode == "offline":
        settings.embedding_provider = "local"

    base_dir = Path(__file__).resolve().parent
    corpus_items = json.loads((base_dir / "corpus" / "research_papers.json").read_text(encoding="utf-8"))
    corpus_by_key = {item["key"]: item for item in corpus_items}

    scenarios = [
        json.loads(line)
        for line in (base_dir / "scenarios.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    results = []
    for scenario in scenarios:
        res = await _evaluate_scenario(scenario, corpus_by_key, use_llm=use_llm)
        results.append(res)

    summary = compute_research_eval_metrics(results)
    print(json.dumps({"mode": mode, "summary": summary, "scenarios": results}, indent=2))
    return 0 if summary["overall_pass_rate"] == 1.0 else 1


def main():
    """CLI entrypoint for ResearchOS multi-source RAG and verification evaluation."""
    parser = argparse.ArgumentParser(description="Run ResearchOS multi-source evaluation.")
    parser.add_argument("--mode", choices=["offline", "live"], default="offline")
    args = parser.parse_args()
    sys.exit(asyncio.run(main_async(args.mode)))


if __name__ == "__main__":
    main()
