from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import find_tenant_record_or_404, get_current_user, get_database
from app.core.constants import FreshnessStatus, ReliabilityTier
from app.retrieval.vector_store import search_workspace_chunks
from app.schemas.research import SearchHitOut, SearchRequest, SearchResponse

router = APIRouter(tags=["search"])


@router.post("/workspaces/{workspace_id}/search", response_model=SearchResponse)
async def semantic_search_workspace(
    workspace_id: str,
    payload: SearchRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Run tenant-isolated semantic MMR retrieval across a workspace's indexed sources."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "workspaces", workspace_id, org_id, label="workspace")

    hits, mode = await search_workspace_chunks(
        db,
        organization_id=org_id,
        workspace_id=workspace_id,
        query_text=payload.query,
        top_k=payload.top_k,
        lambda_mult=payload.lambda_mult,
        max_per_source=payload.max_per_source,
        reliability_tiers=[t.value for t in payload.reliability_tiers]
        if payload.reliability_tiers
        else None,
        freshness_statuses=[f.value for f in payload.freshness_statuses]
        if payload.freshness_statuses
        else None,
    )

    serialized = [
        SearchHitOut(
            chunk_id=h["chunk_id"],
            source_id=h["source_id"],
            source_title=h["source_title"],
            source_type=h["source_type"],
            reliability_tier=ReliabilityTier(h["reliability_tier"]),
            reliability_score=h["reliability_score"],
            freshness_status=FreshnessStatus(h["freshness_status"]),
            page_or_section=h["page_or_section"],
            text=h["text"],
            score=round(float(h["score"]), 4),
            url=h.get("url"),
            published_at=h.get("published_at"),
        )
        for h in hits
    ]

    return SearchResponse(
        query=payload.query,
        retrieval_mode=mode,
        unique_source_count=len({h.source_id for h in serialized}),
        hits=serialized,
    )
