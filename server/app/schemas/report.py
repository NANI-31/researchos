from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class VerifiedCitationRef(BaseModel):
    """Verified link from a report assertion to an evidence claim and source chunk."""

    claim_id: str
    source_id: str
    source_title: str
    chunk_id: str
    page_or_section: str
    verbatim_quote: str


class VerifiedAssertionOut(BaseModel):
    """Citation-verified factual statement retained in a finalized report version."""

    statement: str
    citations: list[VerifiedCitationRef]
    uncertainty_note: str | None = None


class VerifiedReportSectionOut(BaseModel):
    """Section of a finalized citation-verified research report."""

    heading: str
    assertions: list[VerifiedAssertionOut]


class CitationAuditSummary(BaseModel):
    """Audit metrics emitted by the deterministic citation verifier."""

    total_assertions: int = 0
    verified_count: int = 0
    dropped_unsupported_count: int = 0
    citation_precision: float = 1.0


class ReportVersionOut(BaseModel):
    """Immutable versioned research report snapshot."""

    id: str
    report_id: str
    version: int
    run_id: str
    title: str
    executive_summary: str
    sections: list[VerifiedReportSectionOut]
    research_gaps: list[str] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    citation_audit: CitationAuditSummary
    verification_status: str = "unreviewed"
    verified_by: str | None = None
    verification_note: str | None = None
    created_at: datetime


class ReportSummaryOut(BaseModel):
    """Top-level research report record pointing to its latest version."""

    id: str
    organization_id: str
    workspace_id: str
    title: str
    latest_version: int
    latest_run_id: str
    verification_status: Literal["unreviewed", "verified", "disputed"]
    updated_at: datetime


class ReportDetailOut(ReportSummaryOut):
    """Full report record with ordered version history."""

    versions: list[ReportVersionOut] = Field(default_factory=list)


class ReportVerifyRequest(BaseModel):
    """Human reviewer verification payload for a finalized research report."""

    status: Literal["verified", "disputed"]
    note: str = Field(default="", max_length=800)
