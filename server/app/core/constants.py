from enum import StrEnum


class Role(StrEnum):
    """Organization-scoped RBAC roles for ResearchOS."""

    ADMIN = "admin"
    RESEARCHER = "researcher"
    REVIEWER = "reviewer"


class WorkspaceStatus(StrEnum):
    """Lifecycle states for a research workspace."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class SourceType(StrEnum):
    """Supported ingestion source types."""

    PDF = "pdf"
    WEBPAGE = "webpage"
    ARXIV = "arxiv"
    CROSSREF = "crossref"
    OPENALEX = "openalex"


class ReliabilityTier(StrEnum):
    """Evidence reliability classification for ingested sources."""

    PEER_REVIEWED = "peer_reviewed"
    OFFICIAL_REPORT = "official_report"
    PREPRINT = "preprint"
    INTERNAL_PDF = "internal_pdf"
    WEB_ARTICLE = "web_article"


RELIABILITY_SCORES: dict[str, float] = {
    ReliabilityTier.PEER_REVIEWED.value: 0.95,
    ReliabilityTier.OFFICIAL_REPORT.value: 0.90,
    ReliabilityTier.PREPRINT.value: 0.75,
    ReliabilityTier.INTERNAL_PDF.value: 0.75,
    ReliabilityTier.WEB_ARTICLE.value: 0.60,
}


class FreshnessStatus(StrEnum):
    """Source recency categories."""

    CURRENT = "current"
    AGING = "aging"
    STALE = "stale"


class SourceStatus(StrEnum):
    """Processing states for an ingested source."""

    QUEUED = "queued"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class RunStage(StrEnum):
    """Multi-stage LangGraph research synthesis pipeline states."""

    QUEUED = "queued"
    DECOMPOSING = "decomposing"
    RETRIEVING = "retrieving"
    EXTRACTING = "extracting"
    COMPARING = "comparing"
    SYNTHESIZING = "synthesizing"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"


class VerificationStatus(StrEnum):
    """Human verification states for extracted claims."""

    PENDING = "pending"
    VERIFIED = "verified"
    DISPUTED = "disputed"


class ContradictionSeverity(StrEnum):
    """Severity levels for cross-source conflicts."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ResolutionStatus(StrEnum):
    """Human review states for detected contradictions."""

    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
