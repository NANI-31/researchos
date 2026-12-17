import ipaddress
import re
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB safety cap
BLOCKED_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if an IP address is private, loopback, link-local, or reserved."""
    ip_obj = ipaddress.ip_address(ip_str)
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(raw_url: str) -> str:
    """Validate an HTTP(S) URL and block SSRF targets pointing to private or local IPs."""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only http and https URLs are permitted.")
    if not parsed.hostname:
        raise ValueError("URL must include a valid hostname.")

    host = parsed.hostname.lower()
    if host in BLOCKED_HOSTNAMES or host.endswith((".local", ".internal")):
        raise ValueError("Local or internal network URLs are blocked.")

    try:
        ipaddress.ip_address(host)
        if _is_disallowed_ip(host):
            raise ValueError("Private or reserved IP targets are blocked.")
        return cleaned
    except ValueError as exc:
        if "blocked" in str(exc):
            raise

    try:
        addr_infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname: {host}") from exc

    for info in addr_infos:
        resolved_ip = info[4][0]
        if _is_disallowed_ip(resolved_ip):
            raise ValueError("Resolved target IP is inside a private or restricted network.")

    return cleaned


def _extract_article_fields(html: str, final_url: str) -> dict:
    """Extract clean article title, author, publication date, and body text from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "aside"]):
        tag.decompose()

    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    h1 = soup.find("h1")
    if not title and h1:
        title = h1.get_text(" ", strip=True)

    author = None
    author_meta = soup.find("meta", attrs={"name": re.compile(r"^author$", re.IGNORECASE)})
    if author_meta and author_meta.get("content"):
        author = author_meta["content"].strip()

    published_at = None
    for attr in ("article:published_time", "publish_date", "date", "dc.date"):
        meta = soup.find("meta", attrs={"property": attr}) or soup.find("meta", attrs={"name": attr})
        if meta and meta.get("content"):
            published_at = meta["content"].strip()[:10]
            break

    container = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = []
    for block in container.find_all(["h1", "h2", "h3", "p", "li"]):
        text = re.sub(r"\s+", " ", block.get_text(" ", strip=True)).strip()
        if len(text) >= 25:
            paragraphs.append(text)

    body_text = "\n\n".join(paragraphs)
    if not body_text:
        body_text = re.sub(r"\s+", " ", container.get_text(" ", strip=True)).strip()

    return {
        "url": final_url,
        "title": title[:240] if title else urlparse(final_url).netloc,
        "authors": [author] if author else [],
        "published_at": published_at,
        "text": body_text,
    }


async def fetch_webpage(raw_url: str) -> dict:
    """Fetch a public webpage safely (checking redirects for SSRF) and extract text."""
    current_url = validate_public_url(raw_url)
    headers = {"User-Agent": "ResearchOS/0.1 (+https://researchos.local)"}

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
        for _ in range(4):
            response = await client.get(current_url, headers=headers)
            if response.is_redirect and response.headers.get("location"):
                next_url = urljoin(current_url, response.headers["location"])
                current_url = validate_public_url(next_url)
                continue
            response.raise_for_status()
            break
        else:
            raise ValueError("Too many HTTP redirects while fetching URL.")

    content_type = response.headers.get("content-type", "").lower()
    raw_bytes = response.content[:MAX_RESPONSE_BYTES]

    if "application/pdf" in content_type or current_url.lower().endswith(".pdf"):
        return {
            "url": current_url,
            "is_pdf": True,
            "pdf_bytes": raw_bytes,
            "title": urlparse(current_url).path.rsplit("/", 1)[-1] or urlparse(current_url).netloc,
            "authors": [],
            "published_at": None,
            "text": "",
        }

    html = raw_bytes.decode(response.encoding or "utf-8", errors="replace")
    parsed = _extract_article_fields(html, current_url)
    parsed["is_pdf"] = False
    return parsed
