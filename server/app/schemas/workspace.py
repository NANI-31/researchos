from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import WorkspaceStatus


class WorkspaceCreateRequest(BaseModel):
    """Payload to create a new research workspace."""

    title: str = Field(..., min_length=3, max_length=140)
    research_question: str = Field(..., min_length=8, max_length=600)
    domain: str = Field(default="General Research", min_length=2, max_length=80)
    freshness_window_days: int = Field(default=365, ge=30, le=3650)


class WorkspaceUpdateRequest(BaseModel):
    """Payload to update an existing research workspace."""

    title: str | None = Field(default=None, min_length=3, max_length=140)
    research_question: str | None = Field(default=None, min_length=8, max_length=600)
    domain: str | None = Field(default=None, min_length=2, max_length=80)
    freshness_window_days: int | None = Field(default=None, ge=30, le=3650)
    status: WorkspaceStatus | None = None


class WorkspaceOut(BaseModel):
    """Serialized research workspace summary."""

    id: str
    organization_id: str
    title: str
    research_question: str
    domain: str
    freshness_window_days: int
    status: WorkspaceStatus
    source_count: int = 0
    claim_count: int = 0
    open_contradiction_count: int = 0
    latest_report_version: int = 0
    created_by: str
    created_at: datetime
    updated_at: datetime
