from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_database
from app.schemas.auth import AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditLogOut])
async def list_audit_logs(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
    workspace_id: Annotated[str | None, Query()] = None,
    event_type: Annotated[str | None, Query()] = None,
):
    """List immutable governance, ingestion, synthesis, and review logs for the organization."""
    query: dict = {"organizationId": current_user["organizationId"]}
    if workspace_id:
        query["workspaceId"] = workspace_id
    if event_type:
        query["eventType"] = event_type

    docs = (
        await db["auditLogs"]
        .find(query)
        .sort("createdAt", -1)
        .to_list(length=150)
    )
    return [
        AuditLogOut(
            id=str(doc["_id"]),
            organization_id=doc["organizationId"],
            actor_id=doc["actorId"],
            workspace_id=doc.get("workspaceId"),
            event_type=doc["eventType"],
            details=doc.get("details", {}),
            created_at=doc["createdAt"],
        )
        for doc in docs
    ]
