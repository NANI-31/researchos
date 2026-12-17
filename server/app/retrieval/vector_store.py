import numpy as np
from pymongo.errors import OperationFailure, PyMongoError

from app.core.config import settings
from app.retrieval.embeddings import embed_query


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two NumPy vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


def mmr_rerank_diverse(
    query_vector: list[float],
    candidates: list[dict],
    top_k: int = 8,
    lambda_mult: float = 0.65,
    max_per_source: int = 3,
) -> list[dict]:
    """Select relevant yet cross-source diverse chunks via Maximal Marginal Relevance."""
    if not candidates or top_k <= 0:
        return []

    q_arr = np.asarray(query_vector, dtype=np.float32)
    cand_vecs: list[np.ndarray | None] = []
    for cand in candidates:
        emb = cand.get("embedding") or []
        cand_vecs.append(np.asarray(emb, dtype=np.float32) if len(emb) == len(q_arr) else None)

    if any(vec is None for vec in cand_vecs):
        ranked = sorted(candidates, key=lambda c: c["score"], reverse=True)
        picked: list[dict] = []
        counts: dict[str, int] = {}
        for item in ranked:
            sid = item["source_id"]
            if counts.get(sid, 0) >= max_per_source:
                continue
            picked.append(item)
            counts[sid] = counts.get(sid, 0) + 1
            if len(picked) >= top_k:
                break
        return picked

    rel_scores = [
        float(c["score"]) if c["score"] > 0 else _cosine(q_arr, vec)
        for c, vec in zip(candidates, cand_vecs, strict=True)
    ]

    selected_indices: list[int] = []
    remaining_indices = list(range(len(candidates)))
    per_source_counts: dict[str, int] = {}

    first_idx = max(remaining_indices, key=lambda idx: rel_scores[idx])
    selected_indices.append(first_idx)
    remaining_indices.remove(first_idx)
    first_sid = candidates[first_idx]["source_id"]
    per_source_counts[first_sid] = 1

    while remaining_indices and len(selected_indices) < top_k:
        eligible = [
            idx
            for idx in remaining_indices
            if per_source_counts.get(candidates[idx]["source_id"], 0) < max_per_source
        ]
        if not eligible:
            break

        best_idx = eligible[0]
        best_mmr = float("-inf")
        for idx in eligible:
            relevance = rel_scores[idx]
            max_sim_to_selected = max(
                _cosine(cand_vecs[idx], cand_vecs[sel_idx])
                for sel_idx in selected_indices
            )
            mmr_score = lambda_mult * relevance - (1.0 - lambda_mult) * max_sim_to_selected
            if mmr_score > best_mmr:
                best_mmr = mmr_score
                best_idx = idx

        selected_indices.append(best_idx)
        remaining_indices.remove(best_idx)
        sid = candidates[best_idx]["source_id"]
        per_source_counts[sid] = per_source_counts.get(sid, 0) + 1

    return [candidates[idx] for idx in selected_indices]


async def _atlas_vector_search(
    db,
    organization_id: str,
    workspace_id: str,
    query_vector: list[float],
    candidate_limit: int,
) -> list[dict]:
    """Run MongoDB Atlas $vectorSearch with organizationId and workspaceId pre-filtering."""
    pipeline = [
        {
            "$vectorSearch": {
                "index": settings.atlas_vector_index_name,
                "path": "embedding",
                "queryVector": query_vector,
                "numCandidates": max(candidate_limit * 6, 48),
                "limit": candidate_limit,
                "filter": {
                    "$and": [
                        {"organizationId": {"$eq": organization_id}},
                        {"workspaceId": {"$eq": workspace_id}},
                    ]
                },
            }
        },
        {
            "$project": {
                "_id": 1,
                "sourceId": 1,
                "chunkIndex": 1,
                "pageOrSection": 1,
                "text": 1,
                "embedding": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    rows = await db["sourceChunks"].aggregate(pipeline).to_list(length=candidate_limit)
    return [
        {
            "chunk_id": str(row["_id"]),
            "source_id": row["sourceId"],
            "chunk_index": int(row["chunkIndex"]),
            "page_or_section": row["pageOrSection"],
            "text": row["text"],
            "score": float(row.get("score", 0.0)),
            "embedding": row.get("embedding") or [],
        }
        for row in rows
    ]


async def _local_cosine_search(
    db,
    organization_id: str,
    workspace_id: str,
    query_vector: list[float],
    candidate_limit: int,
) -> list[dict]:
    """Compute cosine similarity over workspace sourceChunks when Atlas Vector Search is absent."""
    rows = (
        await db["sourceChunks"]
        .find({"organizationId": organization_id, "workspaceId": workspace_id})
        .to_list(length=1500)
    )
    q_arr = np.asarray(query_vector, dtype=np.float32)

    scored = []
    for row in rows:
        emb = row.get("embedding") or []
        if len(emb) != len(q_arr):
            continue
        score = _cosine(q_arr, np.asarray(emb, dtype=np.float32))
        scored.append(
            {
                "chunk_id": str(row["_id"]),
                "source_id": row["sourceId"],
                "chunk_index": int(row["chunkIndex"]),
                "page_or_section": row["pageOrSection"],
                "text": row["text"],
                "score": score,
                "embedding": emb,
            }
        )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:candidate_limit]


async def search_workspace_chunks(
    db,
    organization_id: str,
    workspace_id: str,
    query_text: str,
    top_k: int = 8,
    lambda_mult: float = 0.65,
    max_per_source: int = 3,
    reliability_tiers: list[str] | None = None,
    freshness_statuses: list[str] | None = None,
) -> tuple[list[dict], str]:
    """Retrieve diverse, source-enriched evidence chunks for a workspace query."""
    query_vector = await embed_query(query_text)
    candidate_limit = max(top_k * 4, 24)

    retrieval_mode = "atlas_vector_search"
    try:
        candidates = await _atlas_vector_search(
            db, organization_id, workspace_id, query_vector, candidate_limit
        )
        if not candidates:
            # Fallback in case Atlas vector index is still syncing or unconfigured
            candidates = await _local_cosine_search(
                db, organization_id, workspace_id, query_vector, candidate_limit
            )
            retrieval_mode = "local_cosine_fallback"
    except (OperationFailure, PyMongoError, AttributeError, NotImplementedError):
        candidates = await _local_cosine_search(
            db, organization_id, workspace_id, query_vector, candidate_limit
        )
        retrieval_mode = "local_cosine_fallback"

    if not candidates:
        return [], retrieval_mode

    source_docs = (
        await db["sources"]
        .find({"organizationId": organization_id, "workspaceId": workspace_id})
        .to_list(length=300)
    )
    source_map = {str(doc["_id"]): doc for doc in source_docs}

    enriched: list[dict] = []
    for cand in candidates:
        src = source_map.get(cand["source_id"])
        if not src:
            continue
        tier = src.get("reliabilityTier", "web_article")
        fresh = src.get("freshnessStatus", "aging")
        if reliability_tiers and tier not in reliability_tiers:
            continue
        if freshness_statuses and fresh not in freshness_statuses:
            continue

        enriched.append(
            {
                **cand,
                "source_title": src.get("title", "Untitled Source"),
                "source_type": src.get("sourceType", "pdf"),
                "reliability_tier": tier,
                "reliability_score": float(src.get("reliabilityScore", 0.6)),
                "freshness_status": fresh,
                "url": src.get("url"),
                "published_at": src.get("publishedAt"),
            }
        )

    reranked = mmr_rerank_diverse(
        query_vector=query_vector,
        candidates=enriched,
        top_k=top_k,
        lambda_mult=lambda_mult,
        max_per_source=max_per_source,
    )
    return reranked, retrieval_mode
