from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import (
    ContradictionSeverity,
    FreshnessStatus,
    ReliabilityTier,
    ResolutionStatus,
    RunStage,
    VerificationStatus,
)


class SearchRequest(BaseModel):
    """Semantic MMR search payload across a workspace's indexed sources."""

    query: str = Field(..., min_length=2, max_length=600)
    top_k: int = Field(default=8, ge=1, le=20)
    lambda_mult: float = Field(default=0.65, ge=0.0, le=1.0)
    max_per_source: int = Field(default=3, ge=1, le=10)
    reliability_tiers: list[ReliabilityTier] | None = None
    freshness_statuses: list[FreshnessStatus] | None = None


class SearchHitOut(BaseModel):
    """Single MMR-ranked evidence chunk returned by semantic search."""

    chunk_id: str
    source_id: str
    source_title: str
    source_type: str
    reliability_tier: ReliabilityTier
    reliability_score: float
    freshness_status: FreshnessStatus
    page_or_section: str
    text: str
    score: float
    url: str | None = None
    published_at: str | None = None


class SearchResponse(BaseModel):
    """Semantic search response with source-diversity summary."""

    query: str
    retrieval_mode: str
    unique_source_count: int
    hits: list[SearchHitOut]


class ResearchRunCreateRequest(BaseModel):
    """Payload to launch a multi-stage LangGraph research synthesis run."""

    question: str | None = Field(default=None, min_length=8, max_length=800)
    top_k_per_subtopic: int = Field(default=6, ge=2, le=15)
    lambda_mult: float = Field(default=0.65, ge=0.0, le=1.0)
    use_llm: bool = True


class SubtopicPlan(BaseModel):
    """LLM-decomposed research subtopics and focused retrieval queries."""

    subtopics: list[str] = Field(..., min_length=2, max_length=5)
    search_queries: list[str] = Field(..., min_length=2, max_length=6)


class ExtractedClaim(BaseModel):
    """Atomic claim extracted from a retrieved source chunk with verbatim quote."""

    subtopic: str
    claim_text: str = Field(..., min_length=10)
    polarity: Literal["supports", "opposes", "neutral"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    source_id: str
    chunk_id: str
    page_or_section: str
    verbatim_quote: str = Field(..., min_length=10)


class ExtractedClaimBatch(BaseModel):
    """Wrapper schema for Instructor structured claim extraction."""

    claims: list[ExtractedClaim] = Field(default_factory=list)


class DetectedContradiction(BaseModel):
    """Cross-source conflict between two extracted claims."""

    topic: str
    claim_a_index: int = Field(..., ge=0)
    claim_b_index: int = Field(..., ge=0)
    conflict_type: Literal[
        "numeric_mismatch",
        "methodology",
        "conclusion_conflict",
        "temporal_drift",
    ]
    severity: ContradictionSeverity
    explanation: str


class DetectedContradictionBatch(BaseModel):
    """Wrapper schema for Instructor contradiction detection."""

    contradictions: list[DetectedContradiction] = Field(default_factory=list)


class ReportAssertion(BaseModel):
    """Single factual statement in a synthesized report linked to claim indices."""

    statement: str = Field(..., min_length=10)
    supporting_claim_indices: list[int] = Field(..., min_length=1)
    uncertainty_note: str | None = None


class ReportSectionOut(BaseModel):
    """Structured report section containing citation-linked assertions."""

    heading: str
    assertions: list[ReportAssertion] = Field(default_factory=list)


class StructuredResearchReport(BaseModel):
    """Full synthesized research report prior to deterministic citation verification."""

    title: str
    executive_summary: str
    sections: list[ReportSectionOut] = Field(..., min_length=1)
    research_gaps: list[str] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)


class EvidenceClaimOut(BaseModel):
    """Serialized persisted evidence claim."""

    id: str
    run_id: str
    subtopic: str
    claim_text: str
    polarity: str
    confidence: float
    source_id: str
    source_title: str = ""
    chunk_id: str
    page_or_section: str
    verbatim_quote: str
    verified_citation: bool
    verification_status: VerificationStatus
    verification_note: str | None = None
    created_at: datetime


class ContradictionOut(BaseModel):
    """Serialized cross-source contradiction record."""

    id: str
    run_id: str
    topic: str
    claim_a_id: str
    claim_b_id: str
    conflict_type: str
    severity: ContradictionSeverity
    explanation: str
    resolution_status: ResolutionStatus
    resolution_note: str | None = None
    created_at: datetime


class ResearchRunOut(BaseModel):
    """Summary and telemetry of a multi-stage LangGraph research run."""

    id: str
    organization_id: str
    workspace_id: str
    question: str
    status: RunStage
    current_stage: RunStage
    subtopics: list[str] = Field(default_factory=list)
    coverage_score: float = 0.0
    source_ids_used: list[str] = Field(default_factory=list)
    stage_timings_ms: dict[str, int] = Field(default_factory=dict)
    tokens_used: int = 0
    report_id: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class ResearchRunDetailOut(ResearchRunOut):
    """Full run details including extracted claims and detected contradictions."""

    claims: list[EvidenceClaimOut] = Field(default_factory=list)
    contradictions: list[ContradictionOut] = Field(default_factory=list)


class ClaimVerifyRequest(BaseModel):
    """Reviewer decision on an individual extracted claim."""

    status: Literal["verified", "disputed"]
    note: str = Field(default="", max_length=500)


class ContradictionResolveRequest(BaseModel):
    """Reviewer resolution decision on a detected contradiction."""

    resolution_status: Literal["resolved", "dismissed"]
    note: str = Field(default="", max_length=500)
