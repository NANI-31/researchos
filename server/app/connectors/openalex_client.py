import httpx

from app.core.config import settings

OPENALEX_WORKS_URL = "https://api.openalex.org/works"


def _decode_inverted_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    """Reconstruct plain abstract text from OpenAlex's abstract_inverted_index."""
    if not inverted_index:
        return ""

    positions: list[tuple[int, str]] = []
    for token, indices in inverted_index.items():
        for idx in indices:
            positions.append((idx, token))
    positions.sort(key=lambda pair: pair[0])
    return " ".join(token for _, token in positions).strip()


def _normalize_openalex_work(work: dict) -> dict | None:
    """Normalize an OpenAlex work JSON object into AcademicSearchResult format."""
    raw_id = (work.get("id") or "").strip()
    title = (work.get("display_name") or work.get("title") or "").strip()
    if not raw_id or not title:
        return None

    short_id = raw_id.rsplit("/", 1)[-1]
    authors = [
        auth.get("author", {}).get("display_name", "").strip()
        for auth in work.get("authorships", [])[:10]
    ]
    authors = [a for a in authors if a]

    primary_loc = work.get("primary_location") or {}
    source_info = primary_loc.get("source") or {}
    venue = source_info.get("display_name")

    oa_info = work.get("open_access") or {}
    pdf_url = primary_loc.get("pdf_url") or oa_info.get("oa_url")
    doi_url = work.get("doi")

    return {
        "external_id": f"openalex:{short_id}",
        "provider": "openalex",
        "title": title,
        "authors": authors,
        "abstract": _decode_inverted_abstract(work.get("abstract_inverted_index")),
        "venue": venue,
        "published_at": work.get("publication_date") or (
            str(work["publication_year"]) if work.get("publication_year") else None
        ),
        "url": doi_url or raw_id,
        "pdf_url": pdf_url,
        "citation_count": work.get("cited_by_count"),
        "is_open_access": bool(oa_info.get("is_oa", False)),
    }


async def search_openalex(query: str, max_results: int = 5) -> list[dict]:
    """Search OpenAlex works API and return normalized scholarly publication hits."""
    cleaned = query.strip()
    if not cleaned:
        return []

    params: dict[str, str | int] = {
        "search": cleaned,
        "per-page": max(1, min(max_results, 15)),
    }
    if settings.openalex_mailto:
        params["mailto"] = settings.openalex_mailto

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(
            OPENALEX_WORKS_URL,
            params=params,
            headers={"User-Agent": "ResearchOS/0.1 (Academic Evidence Workspace)"},
        )
        response.raise_for_status()
        works = response.json().get("results", [])

    results = []
    for work in works:
        normalized = _normalize_openalex_work(work)
        if normalized:
            results.append(normalized)
    return results


async def fetch_openalex_by_id(work_id: str) -> dict | None:
    """Fetch a single work record from OpenAlex by work ID."""
    clean_id = work_id.replace("openalex:", "").strip()
    if not clean_id:
        return None

    params = {"mailto": settings.openalex_mailto} if settings.openalex_mailto else {}
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(
            f"{OPENALEX_WORKS_URL}/{clean_id}",
            params=params,
            headers={"User-Agent": "ResearchOS/0.1 (Academic Evidence Workspace)"},
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return _normalize_openalex_work(response.json())
