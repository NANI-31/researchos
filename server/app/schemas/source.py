from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import (
    FreshnessStatus,
    ReliabilityTier,
    SourceStatus,
    SourceType,
)


class SourceUrlIngestRequest(BaseModel):
    """Payload to ingest a public web article or report into a workspace."""

    url: str = Field(..., min_length=10, max_length=2000)
    title: str | None = Field(default=None, max_length=240)


class AcademicSearchResult(BaseModel):
    """Normalized academic search hit returned by arXiv, Crossref, or OpenAlex."""

    external_id: str
    provider: Literal["arxiv", "crossref", "openalex"]
    title: str
    authors: list[str] = Field(default_factory=list)
    abstract: str = ""
    venue: str | None = None
    published_at: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    citation_count: int | None = None
    is_open_access: bool = False


class AcademicImportRequest(BaseModel):
    """Payload to import an academic paper record into a research workspace."""

    provider: Literal["arxiv", "crossref", "openalex"]
    external_id: str = Field(..., min_length=2, max_length=300)
    title: str = Field(..., min_length=2, max_length=500)
    authors: list[str] = Field(default_factory=list)
    abstract: str = ""
    venue: str | None = None
    published_at: str | None = None
    url: str | None = None
    pdf_url: str | None = None


class SourceOut(BaseModel):
    """Serialized research source metadata with credibility and freshness scoring."""

    id: str
    organization_id: str
    workspace_id: str
    title: str
    source_type: SourceType
    external_id: str | None = None
    authors: list[str] = Field(default_factory=list)
    venue: str | None = None
    published_at: str | None = None
    fetched_at: datetime
    url: str | None = None
    reliability_tier: ReliabilityTier
    reliability_score: float
    freshness_status: FreshnessStatus
    status: SourceStatus
    chunk_count: int = 0
    error_message: str | None = None
    created_by: str
    created_at: datetime
    updated_at: datetime


class SourceChunkOut(BaseModel):
    """Serialized text chunk extracted from an ingested source."""

    id: str
    source_id: str
    chunk_index: int
    page_or_section: str
    text: str
    token_count: int


class IngestionTaskOut(BaseModel):
    """Background ingestion job progress representation."""

    id: str
    source_id: str
    status: str
    progress_pct: int = 0
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class SourceIngestResponse(BaseModel):
    """Combined response returning the created source and its ingestion task."""

    source: SourceOut
    task: IngestionTaskOut
