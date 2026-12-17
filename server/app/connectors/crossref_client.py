import re

import httpx

from app.core.config import settings

CROSSREF_WORKS_URL = "https://api.crossref.org/works"


def _strip_jats(raw_abstract: str | None) -> str:
    """Remove JATS XML tags sometimes returned in Crossref abstracts."""
    if not raw_abstract:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw_abstract)
    return re.sub(r"\s+", " ", no_tags).strip()


def _build_headers() -> dict[str, str]:
    """Build polite Crossref headers including optional mailto contact."""
    contact = f" (mailto:{settings.crossref_mailto})" if settings.crossref_mailto else ""
    return {"User-Agent": f"ResearchOS/0.1{contact}"}


def _format_crossref_date(item: dict) -> str | None:
    """Extract YYYY-MM-DD or YYYY from Crossref date-parts."""
    for key in ("published-print", "published-online", "issued", "created"):
        parts = item.get(key, {}).get("date-parts", [])
        if parts and parts[0]:
            nums = [str(p).zfill(2) for p in parts[0][:3]]
            return "-".join(nums)
    return None


def _normalize_crossref_item(item: dict) -> dict | None:
    """Normalize a Crossref work JSON object into AcademicSearchResult format."""
    doi = (item.get("DOI") or "").strip()
    titles = item.get("title") or []
    title = titles[0].strip() if titles else ""
    if not doi or not title:
        return None

    authors = []
    for author in item.get("author", [])[:10]:
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        full = f"{given} {family}".strip()
        if full:
            authors.append(full)

    venues = item.get("container-title") or []
    venue = venues[0].strip() if venues else item.get("publisher")

    pdf_url = None
    for link in item.get("link", []):
        if "pdf" in (link.get("content-type") or "").lower():
            pdf_url = link.get("URL")
            break

    return {
        "external_id": f"doi:{doi}",
        "provider": "crossref",
        "title": title,
        "authors": authors,
        "abstract": _strip_jats(item.get("abstract")),
        "venue": venue,
        "published_at": _format_crossref_date(item),
        "url": item.get("URL") or f"https://doi.org/{doi}",
        "pdf_url": pdf_url,
        "citation_count": item.get("is-referenced-by-count"),
        "is_open_access": bool(pdf_url),
    }


async def search_crossref(query: str, max_results: int = 5) -> list[dict]:
    """Search Crossref works API and return normalized publication metadata."""
    cleaned = query.strip()
    if not cleaned:
        return []

    params = {
        "query": cleaned,
        "rows": max(1, min(max_results, 15)),
        "select": "DOI,title,author,abstract,container-title,publisher,published-print,published-online,issued,URL,link,is-referenced-by-count",
    }
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(CROSSREF_WORKS_URL, params=params, headers=_build_headers())
        response.raise_for_status()
        items = response.json().get("message", {}).get("items", [])

    results = []
    for item in items:
        normalized = _normalize_crossref_item(item)
        if normalized:
            results.append(normalized)
    return results


async def fetch_crossref_by_doi(doi: str) -> dict | None:
    """Fetch a single publication record from Crossref by DOI."""
    clean_doi = doi.replace("doi:", "").strip()
    if not clean_doi:
        return None

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(
            f"{CROSSREF_WORKS_URL}/{clean_doi}",
            headers=_build_headers(),
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        item = response.json().get("message", {})
        return _normalize_crossref_item(item)
