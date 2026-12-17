from io import BytesIO

from pypdf import PdfReader


def _extract_heading(text: str) -> str | None:
    """Pick the first short non-sentence line as a section heading."""
    for line in text.splitlines():
        cleaned = line.strip()
        if 3 <= len(cleaned) <= 90 and not cleaned.endswith("."):
            return cleaned
    return None


def parse_pdf_bytes(data: bytes) -> list[dict]:
    """Extract page-numbered text and headings from raw PDF bytes."""
    reader = PdfReader(BytesIO(data))
    pages = []

    for page_num, page in enumerate(reader.pages, start=1):
        raw_text = (page.extract_text() or "").strip()
        if not raw_text:
            continue
        pages.append(
            {
                "page_number": page_num,
                "text": raw_text,
                "section_heading": _extract_heading(raw_text),
            }
        )
    return pages
