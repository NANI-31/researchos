from datetime import UTC, datetime
from urllib.parse import urlparse

from app.core.constants import (
    RELIABILITY_SCORES,
    FreshnessStatus,
    ReliabilityTier,
    SourceType,
)

OFFICIAL_DOMAINS = (".gov", ".edu", ".ac.uk", "who.int", "nih.gov", "nist.gov", "europa.eu")


def classify_source_credibility(
    source_type: str,
    url: str | None = None,
    venue: str | None = None,
) -> tuple[ReliabilityTier, float]:
    """Assign a deterministic reliability tier and numeric score based on source provenance."""
    host = (urlparse(url).hostname or "").lower() if url else ""

    if host and any(host.endswith(suffix) or suffix in host for suffix in OFFICIAL_DOMAINS):
        tier = ReliabilityTier.OFFICIAL_REPORT
        return tier, RELIABILITY_SCORES[tier.value]

    if source_type in (SourceType.CROSSREF.value, SourceType.OPENALEX.value):
        if venue and "arxiv" not in venue.lower():
            tier = ReliabilityTier.PEER_REVIEWED
        else:
            tier = ReliabilityTier.PREPRINT
        return tier, RELIABILITY_SCORES[tier.value]

    if source_type == SourceType.ARXIV.value:
        tier = ReliabilityTier.PREPRINT
        return tier, RELIABILITY_SCORES[tier.value]

    if source_type == SourceType.PDF.value:
        tier = ReliabilityTier.INTERNAL_PDF
        return tier, RELIABILITY_SCORES[tier.value]

    tier = ReliabilityTier.WEB_ARTICLE
    return tier, RELIABILITY_SCORES[tier.value]


def _parse_published_date(raw_value: str | datetime | None) -> datetime | None:
    """Parse YYYY, YYYY-MM, YYYY-MM-DD, or ISO timestamp into a UTC datetime."""
    if raw_value is None:
        return None
    if isinstance(raw_value, datetime):
        return raw_value if raw_value.tzinfo else raw_value.replace(tzinfo=UTC)

    text = str(raw_value).strip()
    if not text:
        return None

    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            dt = datetime.strptime(text[:10], fmt)
            return dt.replace(tzinfo=UTC)
        except ValueError:
            continue

    try:
        dt = datetime.fromisoformat(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def compute_freshness_status(
    published_at: str | datetime | None,
    freshness_window_days: int = 365,
    source_type: str = SourceType.WEBPAGE.value,
) -> FreshnessStatus:
    """Classify a source as current, aging, or stale relative to workspace freshness window."""
    parsed = _parse_published_date(published_at)
    if parsed is None:
        if source_type == SourceType.PDF.value:
            return FreshnessStatus.CURRENT
        return FreshnessStatus.AGING

    age_days = max(0, (datetime.now(UTC) - parsed).days)
    if age_days <= freshness_window_days:
        return FreshnessStatus.CURRENT
    if age_days <= freshness_window_days * 2:
        return FreshnessStatus.AGING
    return FreshnessStatus.STALE
