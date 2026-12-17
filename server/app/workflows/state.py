from typing import Any, TypedDict


class ResearchState(TypedDict, total=False):
    """Mutable state passed across the 6 LangGraph research synthesis nodes."""

    organization_id: str
    workspace_id: str
    run_id: str
    question: str
    top_k_per_subtopic: int
    lambda_mult: float
    use_llm: bool

    subtopics: list[str]
    search_queries: list[str]
    retrieved_chunks: list[dict[str, Any]]
    source_map: dict[str, dict[str, Any]]
    extracted_claims: list[dict[str, Any]]
    contradictions: list[dict[str, Any]]
    draft_report: dict[str, Any]
    verified_sections: list[dict[str, Any]]
    citation_audit: dict[str, Any]
    coverage_score: float
    tokens_used: int
    stage_timings_ms: dict[str, int]
    error: str | None
