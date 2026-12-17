from datetime import UTC, datetime

from bson import ObjectId
from pymongo.errors import PyMongoError

from app.core.constants import ResolutionStatus, RunStage, VerificationStatus
from app.services.audit_service import record_audit_log
from app.workflows.research_graph import build_research_graph


async def execute_research_run(
    db,
    organization_id: str,
    workspace_id: str,
    run_id: str,
    actor_id: str,
    question: str,
    top_k_per_subtopic: int = 6,
    lambda_mult: float = 0.65,
    use_llm: bool = True,
) -> None:
    """Execute the 6-stage LangGraph pipeline and persist claims, conflicts, and report versions."""
    run_oid = ObjectId(run_id)
    ws_oid = ObjectId(workspace_id)

    try:
        graph = build_research_graph(db)
        final_state = await graph.ainvoke(
            {
                "organization_id": organization_id,
                "workspace_id": workspace_id,
                "run_id": run_id,
                "question": question,
                "top_k_per_subtopic": top_k_per_subtopic,
                "lambda_mult": lambda_mult,
                "use_llm": use_llm,
                "tokens_used": 0,
                "stage_timings_ms": {},
            }
        )

        now = datetime.now(UTC)
        source_map = final_state.get("source_map", {})
        raw_claims = final_state.get("extracted_claims", [])

        claim_ids: list[str] = []
        claim_docs: list[dict] = []
        for claim in raw_claims:
            cid = ObjectId()
            claim_ids.append(str(cid))
            src_info = source_map.get(claim["source_id"], {})
            claim_docs.append(
                {
                    "_id": cid,
                    "organizationId": organization_id,
                    "workspaceId": workspace_id,
                    "runId": run_id,
                    "subtopic": claim["subtopic"],
                    "claimText": claim["claim_text"],
                    "polarity": claim["polarity"],
                    "confidence": float(claim["confidence"]),
                    "sourceId": claim["source_id"],
                    "sourceTitle": src_info.get("title", "Unknown Source"),
                    "chunkId": claim["chunk_id"],
                    "pageOrSection": claim["page_or_section"],
                    "verbatimQuote": claim["verbatim_quote"],
                    "verifiedCitation": bool(claim.get("verified_citation", False)),
                    "verificationStatus": VerificationStatus.PENDING.value,
                    "verificationNote": None,
                    "createdAt": now,
                }
            )

        if claim_docs:
            await db["evidenceClaims"].insert_many(claim_docs)

        # Map placeholder claim_<idx> references in verified_sections to persisted claim IDs
        verified_sections = final_state.get("verified_sections", [])
        for section in verified_sections:
            for assertion in section.get("assertions", []):
                for cit in assertion.get("citations", []):
                    raw_cid = str(cit.get("claim_id", ""))
                    if raw_cid.startswith("claim_"):
                        idx = int(raw_cid.split("_", 1)[1])
                        if 0 <= idx < len(claim_ids):
                            cit["claim_id"] = claim_ids[idx]

        contradiction_docs: list[dict] = []
        for conflict in final_state.get("contradictions", []):
            idx_a = int(conflict["claim_a_index"])
            idx_b = int(conflict["claim_b_index"])
            if not (0 <= idx_a < len(claim_ids) and 0 <= idx_b < len(claim_ids)):
                continue
            contradiction_docs.append(
                {
                    "_id": ObjectId(),
                    "organizationId": organization_id,
                    "workspaceId": workspace_id,
                    "runId": run_id,
                    "topic": conflict["topic"],
                    "claimAId": claim_ids[idx_a],
                    "claimBId": claim_ids[idx_b],
                    "conflictType": conflict["conflict_type"],
                    "severity": conflict["severity"],
                    "explanation": conflict["explanation"],
                    "resolutionStatus": ResolutionStatus.OPEN.value,
                    "resolutionNote": None,
                    "createdAt": now,
                }
            )

        if contradiction_docs:
            await db["contradictions"].insert_many(contradiction_docs)

        draft_report = final_state.get("draft_report", {})
        citation_audit = final_state.get(
            "citation_audit",
            {
                "total_assertions": 0,
                "verified_count": 0,
                "dropped_unsupported_count": 0,
                "citation_precision": 1.0,
            },
        )

        existing_report = await db["researchReports"].find_one(
            {"organizationId": organization_id, "workspaceId": workspace_id}
        )
        if existing_report:
            report_id = str(existing_report["_id"])
            next_version = int(existing_report.get("latestVersion", 0)) + 1
            await db["researchReports"].update_one(
                {"_id": existing_report["_id"], "organizationId": organization_id},
                {
                    "$set": {
                        "title": draft_report.get("title", existing_report["title"]),
                        "latestVersion": next_version,
                        "latestRunId": run_id,
                        "verificationStatus": "unreviewed",
                        "updatedAt": now,
                    }
                },
            )
        else:
            report_oid = ObjectId()
            report_id = str(report_oid)
            next_version = 1
            await db["researchReports"].insert_one(
                {
                    "_id": report_oid,
                    "organizationId": organization_id,
                    "workspaceId": workspace_id,
                    "title": draft_report.get("title", f"Research Brief: {question[:90]}"),
                    "latestVersion": 1,
                    "latestRunId": run_id,
                    "verificationStatus": "unreviewed",
                    "createdAt": now,
                    "updatedAt": now,
                }
            )

        await db["reportVersions"].insert_one(
            {
                "_id": ObjectId(),
                "organizationId": organization_id,
                "workspaceId": workspace_id,
                "reportId": report_id,
                "version": next_version,
                "runId": run_id,
                "title": draft_report.get("title", f"Research Brief: {question[:90]}"),
                "executiveSummary": draft_report.get("executive_summary", ""),
                "sections": verified_sections,
                "researchGaps": draft_report.get("research_gaps", []),
                "uncertaintyNotes": draft_report.get("uncertainty_notes", []),
                "citationAudit": citation_audit,
                "verificationStatus": "unreviewed",
                "verifiedBy": None,
                "verificationNote": None,
                "createdAt": now,
            }
        )

        source_ids_used = sorted({c["source_id"] for c in raw_claims})
        coverage_score = float(final_state.get("coverage_score", 0.0))
        timings = final_state.get("stage_timings_ms", {})
        tokens_used = int(final_state.get("tokens_used", 0))

        await db["researchRuns"].update_one(
            {"_id": run_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": RunStage.COMPLETED.value,
                    "currentStage": RunStage.COMPLETED.value,
                    "subtopics": final_state.get("subtopics", []),
                    "coverageScore": coverage_score,
                    "sourceIdsUsed": source_ids_used,
                    "stageTimingsMs": timings,
                    "tokensUsed": tokens_used,
                    "reportId": report_id,
                    "errorMessage": None,
                    "updatedAt": now,
                }
            },
        )

        await db["workspaces"].update_one(
            {"_id": ws_oid, "organizationId": organization_id},
            {"$set": {"latestReportVersion": next_version, "updatedAt": now}},
        )

        if citation_audit.get("dropped_unsupported_count", 0) > 0:
            await record_audit_log(
                db,
                organization_id=organization_id,
                actor_id=actor_id,
                workspace_id=workspace_id,
                event_type="citation.rejected",
                details={
                    "runId": run_id,
                    "reportId": report_id,
                    "droppedCount": citation_audit["dropped_unsupported_count"],
                },
            )

        await record_audit_log(
            db,
            organization_id=organization_id,
            actor_id=actor_id,
            workspace_id=workspace_id,
            event_type="research.completed",
            details={
                "runId": run_id,
                "reportId": report_id,
                "version": next_version,
                "claimsCount": len(claim_docs),
                "contradictionsCount": len(contradiction_docs),
                "coverageScore": coverage_score,
            },
        )
    except (ValueError, RuntimeError, PyMongoError, KeyError, TypeError) as exc:
        err_msg = str(exc)[:400]
        now = datetime.now(UTC)
        await db["researchRuns"].update_one(
            {"_id": run_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": RunStage.FAILED.value,
                    "currentStage": RunStage.FAILED.value,
                    "errorMessage": err_msg,
                    "updatedAt": now,
                }
            },
        )
        await record_audit_log(
            db,
            organization_id=organization_id,
            actor_id=actor_id,
            workspace_id=workspace_id,
            event_type="research.failed",
            details={"runId": run_id, "error": err_msg},
        )
