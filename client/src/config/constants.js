export const ROLES = {
  ADMIN: 'admin',
  RESEARCHER: 'researcher',
  REVIEWER: 'reviewer',
}

export const SOURCE_TYPES = {
  PDF: 'pdf',
  WEBPAGE: 'webpage',
  ARXIV: 'arxiv',
  CROSSREF: 'crossref',
  OPENALEX: 'openalex',
}

export const RELIABILITY_TIERS = {
  PEER_REVIEWED: 'peer_reviewed',
  OFFICIAL_REPORT: 'official_report',
  PREPRINT: 'preprint',
  INTERNAL_PDF: 'internal_pdf',
  WEB_ARTICLE: 'web_article',
}

export const FRESHNESS_STATUS = {
  CURRENT: 'current',
  AGING: 'aging',
  STALE: 'stale',
}

export const RUN_STAGES = [
  'queued',
  'decomposing',
  'retrieving',
  'extracting',
  'comparing',
  'synthesizing',
  'validating',
  'completed',
]
