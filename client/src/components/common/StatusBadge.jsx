import { Badge } from '@/components/ui/Badge'

const STATUS_VARIANTS = {
  ready: 'success',
  completed: 'success',
  verified: 'success',
  current: 'success',
  peer_reviewed: 'success',
  official_report: 'accent',
  preprint: 'accent',
  internal_pdf: 'default',
  web_article: 'warning',
  aging: 'warning',
  queued: 'warning',
  processing: 'accent',
  running: 'accent',
  stale: 'danger',
  failed: 'danger',
  disputed: 'danger',
  active: 'success',
  archived: 'default',
}

export function StatusBadge({ value, label }) {
  const key = String(value || '').toLowerCase()
  const text = label || key.replace(/_/g, ' ')
  return <Badge variant={STATUS_VARIANTS[key] || 'default'}>{text}</Badge>
}
