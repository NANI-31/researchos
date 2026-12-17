import re
import xml.etree.ElementTree as ET

import httpx

ARXIV_API_URL = "https://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def _clean_text(value: str | None) -> str:
    """Collapse internal whitespace and newlines into single spaces."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def _parse_arxiv_feed(xml_text: str) -> list[dict]:
    """Parse an arXiv Atom XML response into normalized AcademicSearchResult dicts."""
    root = ET.fromstring(xml_text)
    results = []

    for entry in root.findall("atom:entry", ATOM_NS):
        raw_id = _clean_text(entry.findtext("atom:id", default="", namespaces=ATOM_NS))
        title = _clean_text(entry.findtext("atom:title", default="", namespaces=ATOM_NS))
        if not raw_id or not title:
            continue

        short_id = raw_id.rsplit("/abs/", 1)[-1]
        abstract = _clean_text(entry.findtext("atom:summary", default="", namespaces=ATOM_NS))
        published = _clean_text(entry.findtext("atom:published", default="", namespaces=ATOM_NS))
        journal_ref = _clean_text(entry.findtext("arxiv:journal_ref", default="", namespaces=ATOM_NS))

        authors = [
            _clean_text(author.findtext("atom:name", default="", namespaces=ATOM_NS))
            for author in entry.findall("atom:author", ATOM_NS)
        ]
        authors = [a for a in authors if a]

        pdf_url = None
        for link in entry.findall("atom:link", ATOM_NS):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href")
                break
        if not pdf_url and short_id:
            pdf_url = f"https://arxiv.org/pdf/{short_id}.pdf"

        results.append(
            {
                "external_id": f"arxiv:{short_id}",
                "provider": "arxiv",
                "title": title,
                "authors": authors[:10],
                "abstract": abstract,
                "venue": journal_ref or "arXiv Preprint",
                "published_at": published[:10] if published else None,
                "url": f"https://arxiv.org/abs/{short_id}",
                "pdf_url": pdf_url,
                "citation_count": None,
                "is_open_access": True,
            }
        )

    return results


async def search_arxiv(query: str, max_results: int = 5) -> list[dict]:
    """Query the public arXiv Atom API and return normalized paper metadata."""
    cleaned = query.strip()
    if not cleaned:
        return []

    params = {
        "search_query": f"all:{cleaned}",
        "start": 0,
        "max_results": max(1, min(max_results, 15)),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(
            ARXIV_API_URL,
            params=params,
            headers={"User-Agent": "ResearchOS/0.1 (Academic Evidence Workspace)"},
        )
        response.raise_for_status()
        return _parse_arxiv_feed(response.text)


async def fetch_arxiv_by_id(arxiv_id: str) -> dict | None:
    """Fetch a single arXiv paper entry by its identifier."""
    clean_id = arxiv_id.replace("arxiv:", "").strip()
    if not clean_id:
        return None

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(
            ARXIV_API_URL,
            params={"id_list": clean_id},
            headers={"User-Agent": "ResearchOS/0.1 (Academic Evidence Workspace)"},
        )
        response.raise_for_status()
        entries = _parse_arxiv_feed(response.text)
        return entries[0] if entries else None
