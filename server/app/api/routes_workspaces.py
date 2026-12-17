from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    find_tenant_record_or_404,
    get_current_user,
    get_database,
    require_roles,
)
from app.core.constants import ResolutionStatus, Role, WorkspaceStatus
from app.schemas.workspace import (
    WorkspaceCreateRequest,
    WorkspaceOut,
    WorkspaceUpdateRequest,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


async def _serialize_workspace(db, doc: dict) -> WorkspaceOut:
    """Serialize a MongoDB workspace document with live source, claim, and contradiction counts."""
    org_id = doc["organizationId"]
    ws_id = str(doc["_id"])

    source_count = await db["sources"].count_documents(
        {"organizationId": org_id, "workspaceId": ws_id}
    )
    claim_count = await db["evidenceClaims"].count_documents(
        {"organizationId": org_id, "workspaceId": ws_id}
    )
    open_contradictions = await db["contradictions"].count_documents(
        {
            "organizationId": org_id,
            "workspaceId": ws_id,
            "resolutionStatus": ResolutionStatus.OPEN.value,
        }
    )

    return WorkspaceOut(
        id=ws_id,
        organization_id=org_id,
        title=doc["title"],
        research_question=doc["researchQuestion"],
        domain=doc.get("domain", "General Research"),
        freshness_window_days=doc.get("freshnessWindowDays", 365),
        status=WorkspaceStatus(doc.get("status", WorkspaceStatus.ACTIVE.value)),
        source_count=source_count,
        claim_count=claim_count,
        open_contradiction_count=open_contradictions,
        latest_report_version=doc.get("latestReportVersion", 0),
        created_by=doc["createdBy"],
        created_at=doc["createdAt"],
        updated_at=doc["updatedAt"],
    )


@router.get("", response_model=list[WorkspaceOut])
async def list_workspaces(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
    status_filter: Annotated[WorkspaceStatus | None, Query(alias="status")] = None,
):
    """List all research workspaces belonging to the current organization."""
    query: dict = {"organizationId": current_user["organizationId"]}
    if status_filter is not None:
        query["status"] = status_filter.value

    docs = (
        await db["workspaces"]
        .find(query)
        .sort("updatedAt", -1)
        .to_list(length=100)
    )
    return [await _serialize_workspace(db, doc) for doc in docs]


@router.post("", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreateRequest,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Create a new tenant-scoped research workspace."""
    now = datetime.now(UTC)
    org_id = current_user["organizationId"]
    ws_oid = ObjectId()
    ws_id = str(ws_oid)

    doc = {
        "_id": ws_oid,
        "organizationId": org_id,
        "title": payload.title.strip(),
        "researchQuestion": payload.research_question.strip(),
        "domain": payload.domain.strip(),
        "freshnessWindowDays": payload.freshness_window_days,
        "status": WorkspaceStatus.ACTIVE.value,
        "sourceCount": 0,
        "latestReportVersion": 0,
        "createdBy": current_user["id"],
        "createdAt": now,
        "updatedAt": now,
    }
    await db["workspaces"].insert_one(doc)

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=ws_id,
        event_type="workspace.created",
        details={"title": doc["title"], "domain": doc["domain"]},
    )

    return await _serialize_workspace(db, doc)


@router.get("/{workspace_id}", response_model=WorkspaceOut)
async def get_workspace(
    workspace_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Fetch a single research workspace scoped to the user's organization."""
    doc = await find_tenant_record_or_404(
        db,
        "workspaces",
        workspace_id,
        current_user["organizationId"],
        label="workspace",
    )
    return await _serialize_workspace(db, doc)


@router.patch("/{workspace_id}", response_model=WorkspaceOut)
async def update_workspace(
    workspace_id: str,
    payload: WorkspaceUpdateRequest,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Update title, research question, domain, freshness window, or status."""
    org_id = current_user["organizationId"]
    doc = await find_tenant_record_or_404(
        db,
        "workspaces",
        workspace_id,
        org_id,
        label="workspace",
    )

    updates: dict = {"updatedAt": datetime.now(UTC)}
    if payload.title is not None:
        updates["title"] = payload.title.strip()
    if payload.research_question is not None:
        updates["researchQuestion"] = payload.research_question.strip()
    if payload.domain is not None:
        updates["domain"] = payload.domain.strip()
    if payload.freshness_window_days is not None:
        updates["freshnessWindowDays"] = payload.freshness_window_days
    if payload.status is not None:
        updates["status"] = payload.status.value

    await db["workspaces"].update_one(
        {"_id": doc["_id"], "organizationId": org_id},
        {"$set": updates},
    )
    doc.update(updates)

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=workspace_id,
        event_type="workspace.updated",
        details={"updatedFields": [k for k in updates if k != "updatedAt"]},
    )

    return await _serialize_workspace(db, doc)
