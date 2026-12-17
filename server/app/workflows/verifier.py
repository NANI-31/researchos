import re

from app.schemas.research import ExtractedClaim, StructuredResearchReport


def _normalize_text(text: str) -> str:
    """Collapse whitespace and lowercase text for quote verification."""
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _quote_matches_chunk(verbatim_quote: str, chunk_text: str) -> bool:
    """Verify that a claimed verbatim quote exists in the retrieved chunk text."""
    norm_quote = _normalize_text(verbatim_quote)
    norm_chunk = _normalize_text(chunk_text)
    if not norm_quote or not norm_chunk:
        return False

    if norm_quote in norm_chunk:
        return True

    q_tokens = re.findall(r"[a-z0-9]+", norm_quote)
    c_tokens = set(re.findall(r"[a-z0-9]+", norm_chunk))
    if not q_tokens:
        return False
    overlap = sum(1 for tok in q_tokens if tok in c_tokens) / len(q_tokens)
    return overlap >= 0.75


def verify_claims_and_report(
    claims: list[ExtractedClaim],
    report: StructuredResearchReport,
    retrieved_chunks: list[dict],
    source_map: dict[str, dict],
    subtopics: list[str],
    claim_ids: list[str] | None = None,
) -> tuple[list[bool], list[dict], dict, float]:
    """Deterministically validate claim citations and strip unsupported report assertions."""
    chunk_lookup = {
        (c["source_id"], c["chunk_id"]): c
        for c in retrieved_chunks
    }

    claim_verified: list[bool] = []
    for claim in claims:
        chunk = chunk_lookup.get((claim.source_id, claim.chunk_id))
        is_valid = bool(chunk and _quote_matches_chunk(claim.verbatim_quote, chunk["text"]))
        claim_verified.append(is_valid)

    total_assertions = 0
    verified_count = 0
    dropped_count = 0
    verified_sections: list[dict] = []
    covered_subtopics: set[str] = set()

    for section in report.sections:
        kept_assertions: list[dict] = []
        for assertion in section.assertions:
            total_assertions += 1
            citation_refs: list[dict] = []

            for idx in assertion.supporting_claim_indices:
                if idx < 0 or idx >= len(claims) or not claim_verified[idx]:
                    continue
                claim = claims[idx]
                src_info = source_map.get(claim.source_id, {})
                citation_refs.append(
                    {
                        "claim_id": claim_ids[idx] if claim_ids and idx < len(claim_ids) else f"claim_{idx}",
                        "source_id": claim.source_id,
                        "source_title": src_info.get("title", "Unknown Source"),
                        "chunk_id": claim.chunk_id,
                        "page_or_section": claim.page_or_section,
                        "verbatim_quote": claim.verbatim_quote,
                    }
                )
                covered_subtopics.add(claim.subtopic)

            if citation_refs:
                verified_count += 1
                kept_assertions.append(
                    {
                        "statement": assertion.statement,
                        "citations": citation_refs,
                        "uncertainty_note": assertion.uncertainty_note,
                    }
                )
            else:
                dropped_count += 1

        if kept_assertions:
            verified_sections.append(
                {
                    "heading": section.heading,
                    "assertions": kept_assertions,
                }
            )

    precision = round(verified_count / total_assertions, 3) if total_assertions else 1.0
    audit = {
        "total_assertions": total_assertions,
        "verified_count": verified_count,
        "dropped_unsupported_count": dropped_count,
        "citation_precision": precision,
    }

    if subtopics:
        matched_topics = sum(
            1
            for topic in subtopics
            if any(
                topic.lower() in cov.lower() or cov.lower() in topic.lower()
                for cov in covered_subtopics
            )
        )
        coverage_score = round(matched_topics / len(subtopics), 2)
    else:
        coverage_score = 1.0 if verified_count else 0.0

    return claim_verified, verified_sections, audit, coverage_score
