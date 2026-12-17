from langchain_text_splitters import RecursiveCharacterTextSplitter


def estimate_token_count(text: str) -> int:
    """Estimate token count for a chunk without loading a local tokenizer."""
    words = len(text.split())
    chars = max(1, len(text) // 4)
    return max(words, chars)


def chunk_pages(
    pages: list[dict],
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Split page-numbered PDF records into overlapping chunks preserving page provenance."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )

    records = []
    chunk_idx = 0

    for page in pages:
        cleaned = (page.get("text") or "").strip()
        if not cleaned:
            continue

        page_num = page.get("page_number", 1)
        heading = page.get("section_heading")
        label = f"Page {page_num}" + (f" · {heading}" if heading else "")

        for piece in splitter.split_text(cleaned):
            text = piece.strip()
            if not text:
                continue
            records.append(
                {
                    "chunk_index": chunk_idx,
                    "page_or_section": label[:120],
                    "text": text,
                    "token_count": estimate_token_count(text),
                }
            )
            chunk_idx += 1

    return records


def chunk_plain_text(
    text: str,
    section_label: str = "Web / Abstract",
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Split non-paginated text (web articles, abstracts) into overlapping chunks."""
    cleaned = (text or "").strip()
    if not cleaned:
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )

    records = []
    for idx, piece in enumerate(splitter.split_text(cleaned)):
        piece_clean = piece.strip()
        if not piece_clean:
            continue
        records.append(
            {
                "chunk_index": idx,
                "page_or_section": f"{section_label} · Part {idx + 1}",
                "text": piece_clean,
                "token_count": estimate_token_count(piece_clean),
            }
        )
    return records
