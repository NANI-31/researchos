from datetime import UTC, datetime

from bson import ObjectId


async def record_audit_log(
    db,
    organization_id: str,
    actor_id: str,
    event_type: str,
    workspace_id: str | None = None,
    details: dict | None = None,
) -> str:
    """Insert an immutable organization audit event into MongoDB."""
    doc = {
        "_id": ObjectId(),
        "organizationId": organization_id,
        "actorId": actor_id,
        "workspaceId": workspace_id,
        "eventType": event_type,
        "details": details or {},
        "createdAt": datetime.now(UTC),
    }
    await db["auditLogs"].insert_one(doc)
    return str(doc["_id"])
