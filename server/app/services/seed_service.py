from datetime import UTC, datetime

from bson import ObjectId

from app.core.constants import WorkspaceStatus


async def seed_organization_defaults(db, organization_id: str, actor_id: str) -> dict:
    """Create a starter research workspace when a new organization registers."""
    existing_count = await db["workspaces"].count_documents({"organizationId": organization_id})
    if existing_count > 0:
        return {"workspaces": 0}

    now = datetime.now(UTC)
    workspace_doc = {
        "_id": ObjectId(),
        "organizationId": organization_id,
        "title": "Enterprise RAG Grounding & Evaluation Benchmark",
        "researchQuestion": (
            "How do Maximal Marginal Relevance (MMR), structured schema validation, and "
            "citation verification affect factual faithfulness in multi-document RAG?"
        ),
        "domain": "AI Engineering",
        "freshnessWindowDays": 365,
        "status": WorkspaceStatus.ACTIVE.value,
        "sourceCount": 0,
        "latestReportVersion": 0,
        "createdBy": actor_id,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["workspaces"].insert_one(workspace_doc)
    return {"workspaces": 1}
