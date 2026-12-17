import asyncio
import json
from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import (
    find_tenant_record_or_404,
    get_current_user,
    get_database,
    require_roles,
)
from app.core.constants import (
    ContradictionSeverity,
    ResolutionStatus,
    Role,
    RunStage,
    VerificationStatus,
)
from app.schemas.research import (
    ClaimVerifyRequest,
    ContradictionOut,
    ContradictionResolveRequest,
    EvidenceClaimOut,
    ResearchRunCreateRequest,
    ResearchRunDetailOut,
    ResearchRunOut,
)
from app.services.audit_service import record_audit_log
from app.services.research_runner import execute_research_run

router = APIRouter(tags=["research"])
TERMINAL_STAGES = {RunStage.COMPLETED.value, RunStage.FAILED.value}


def _serialize_run(doc: dict) -> ResearchRunOut:
    """Serialize a researchRuns MongoDB document into ResearchRunOut."""
    return ResearchRunOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        workspace_id=doc["workspaceId"],
        question=doc["question"],
        status=RunStage(doc["status"]),
        current_stage=RunStage(doc["currentStage"]),
        subtopics=doc.get("subtopics", []),
        coverage_score=float(doc.get("coverageScore", 0.0)),
        source_ids_used=doc.get("sourceIdsUsed", []),
        stage_timings_ms=doc.get("stageTimingsMs", {}),
        tokens_used=int(doc.get("tokensUsed", 0)),
        report_id=doc.get("reportId"),
        error_message=doc.get("errorMessage"),
        created_at=doc["createdAt"],
        updated_at=doc["updatedAt"],
    )


def _serialize_claim(doc: dict) -> EvidenceClaimOut:
    """Serialize an evidenceClaims MongoDB document into EvidenceClaimOut."""
    return EvidenceClaimOut(
        id=str(doc["_id"]),
        run_id=doc["runId"],
        subtopic=doc["subtopic"],
        claim_text=doc["claimText"],
        polarity=doc["polarity"],
        confidence=float(doc["confidence"]),
        source_id=doc["sourceId"],
        source_title=doc.get("sourceTitle", ""),
        chunk_id=doc["chunkId"],
        page_or_section=doc["pageOrSection"],
        verbatim_quote=doc["verbatimQuote"],
        verified_citation=bool(doc.get("verifiedCitation", False)),
        verification_status=VerificationStatus(doc.get("verificationStatus", "pending")),
        verification_note=doc.get("verificationNote"),
        created_at=doc["createdAt"],
    )


def _serialize_contradiction(doc: dict) -> ContradictionOut:
    """Serialize a contradictions MongoDB document into ContradictionOut."""
    return ContradictionOut(
        id=str(doc["_id"]),
        run_id=doc["runId"],
        topic=doc["topic"],
        claim_a_id=doc["claimAId"],
        claim_b_id=doc["claimBId"],
        conflict_type=doc["conflictType"],
        severity=ContradictionSeverity(doc["severity"]),
        explanation=doc["explanation"],
        resolution_status=ResolutionStatus(doc.get("resolutionStatus", "open")),
        resolution_note=doc.get("resolutionNote"),
        created_at=doc["createdAt"],
    )


@router.get("/workspaces/{workspace_id}/runs", response_model=list[ResearchRunOut])
async def list_workspace_runs(
    workspace_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """List research synthesis runs for a workspace."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "workspaces", workspace_id, org_id, label="workspace")

    docs = (
        await db["researchRuns"]
        .find({"organizationId": org_id, "workspaceId": workspace_id})
        .sort("createdAt", -1)
        .to_list(length=50)
    )
    return [_serialize_run(doc) for doc in docs]


@router.post(
    "/workspaces/{workspace_id}/runs",
    response_model=ResearchRunOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_research_run(
    workspace_id: str,
    payload: ResearchRunCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Launch a 6-stage LangGraph research synthesis run in the background."""
    org_id = current_user["organizationId"]
    ws_doc = await find_tenant_record_or_404(
        db, "workspaces", workspace_id, org_id, label="workspace"
    )

    ready_sources = await db["sources"].count_documents(
        {"organizationId": org_id, "workspaceId": workspace_id, "status": "ready"}
    )
    if ready_sources == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Add and process at least one ready source before running synthesis.",
        )

    now = datetime.now(UTC)
    run_oid = ObjectId()
    run_id = str(run_oid)
    question = (payload.question or ws_doc["researchQuestion"]).strip()

    run_doc = {
        "_id": run_oid,
        "organizationId": org_id,
        "workspaceId": workspace_id,
        "question": question,
        "status": RunStage.QUEUED.value,
        "currentStage": RunStage.QUEUED.value,
        "subtopics": [],
        "coverageScore": 0.0,
        "sourceIdsUsed": [],
        "stageTimingsMs": {},
        "tokensUsed": 0,
        "reportId": None,
        "errorMessage": None,
        "createdBy": current_user["id"],
        "createdAt": now,
        "updatedAt": now,
    }
    await db["researchRuns"].insert_one(run_doc)

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=workspace_id,
        event_type="research.started",
        details={"runId": run_id, "question": question},
    )

    background_tasks.add_task(
        execute_research_run,
        db,
        org_id,
        workspace_id,
        run_id,
        current_user["id"],
        question,
        payload.top_k_per_subtopic,
        payload.lambda_mult,
        payload.use_llm,
    )

    return _serialize_run(run_doc)


@router.get("/runs/{run_id}", response_model=ResearchRunDetailOut)
async def get_research_run_detail(
    run_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Return a research run's stage telemetry, extracted claims, and contradictions."""
    org_id = current_user["organizationId"]
    run_doc = await find_tenant_record_or_404(
        db, "researchRuns", run_id, org_id, label="research run"
    )

    claim_docs = (
        await db["evidenceClaims"]
        .find({"organizationId": org_id, "runId": run_id})
        .sort("createdAt", 1)
        .to_list(length=200)
    )
    conflict_docs = (
        await db["contradictions"]
        .find({"organizationId": org_id, "runId": run_id})
        .sort("createdAt", 1)
        .to_list(length=100)
    )

    base = _serialize_run(run_doc).model_dump()
    return ResearchRunDetailOut(
        **base,
        claims=[_serialize_claim(doc) for doc in claim_docs],
        contradictions=[_serialize_contradiction(doc) for doc in conflict_docs],
    )


@router.get("/runs/{run_id}/stream")
async def stream_research_run(
    run_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Stream live LangGraph stage progress for a research run via SSE."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "researchRuns", run_id, org_id, label="research run")

    async def event_generator():
        last_signature = None
        for _ in range(180):
            doc = await db["researchRuns"].find_one(
                {"_id": ObjectId(run_id), "organizationId": org_id}
            )
            if not doc:
                yield f"event: error\ndata: {json.dumps({'detail': 'Run not found.'})}\n\n"
                return

            payload = {
                "run_id": run_id,
                "status": doc["status"],
                "current_stage": doc["currentStage"],
                "subtopics": doc.get("subtopics", []),
                "coverage_score": doc.get("coverageScore", 0.0),
                "report_id": doc.get("reportId"),
                "stage_timings_ms": doc.get("stageTimingsMs", {}),
                "error_message": doc.get("errorMessage"),
            }
            signature = (doc["status"], doc["currentStage"], len(doc.get("subtopics", [])))
            if signature != last_signature:
                yield f"event: stage\ndata: {json.dumps(payload)}\n\n"
                last_signature = signature

            if doc["status"] in TERMINAL_STAGES:
                event_name = "done" if doc["status"] == RunStage.COMPLETED.value else "error"
                yield f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"
                return

            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.post("/claims/{claim_id}/verify", response_model=EvidenceClaimOut)
async def verify_claim(
    claim_id: str,
    payload: ClaimVerifyRequest,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.REVIEWER))],
    db: Annotated[object, Depends(get_database)],
):
    """Mark an extracted claim as human-verified or disputed."""
    org_id = current_user["organizationId"]
    claim_doc = await find_tenant_record_or_404(
        db, "evidenceClaims", claim_id, org_id, label="claim"
    )

    await db["evidenceClaims"].update_one(
        {"_id": claim_doc["_id"], "organizationId": org_id},
        {
            "$set": {
                "verificationStatus": payload.status,
                "verificationNote": payload.note.strip() or None,
            }
        },
    )
    claim_doc["verificationStatus"] = payload.status
    claim_doc["verificationNote"] = payload.note.strip() or None

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=claim_doc["workspaceId"],
        event_type="claim.verified",
        details={"claimId": claim_id, "status": payload.status},
    )
    return _serialize_claim(claim_doc)


@router.post("/contradictions/{contradiction_id}/resolve", response_model=ContradictionOut)
async def resolve_contradiction(
    contradiction_id: str,
    payload: ContradictionResolveRequest,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.REVIEWER))],
    db: Annotated[object, Depends(get_database)],
):
    """Resolve or dismiss a detected cross-source contradiction."""
    org_id = current_user["organizationId"]
    conflict_doc = await find_tenant_record_or_404(
        db, "contradictions", contradiction_id, org_id, label="contradiction"
    )

    await db["contradictions"].update_one(
        {"_id": conflict_doc["_id"], "organizationId": org_id},
        {
            "$set": {
                "resolutionStatus": payload.resolution_status,
                "resolutionNote": payload.note.strip() or None,
            }
        },
    )
    conflict_doc["resolutionStatus"] = payload.resolution_status
    conflict_doc["resolutionNote"] = payload.note.strip() or None

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=conflict_doc["workspaceId"],
        event_type="contradiction.resolved",
        details={"contradictionId": contradiction_id, "status": payload.resolution_status},
    )
    return _serialize_contradiction(conflict_doc)
