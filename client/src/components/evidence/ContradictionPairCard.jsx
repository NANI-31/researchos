import { AlertTriangle, CheckCircle2, XCircle } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'

const SEVERITY_VARIANTS = {
  high: 'danger',
  medium: 'warning',
  low: 'accent',
}

export function ContradictionPairCard({ conflict, claimsById, canResolve, onResolve }) {
  const claimA = claimsById[conflict.claim_a_id]
  const claimB = claimsById[conflict.claim_b_id]

  return (
    <Card className="border-amber-200/80 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-warning" />
          <span className="text-sm font-semibold text-ink">{conflict.topic}</span>
          <Badge variant={SEVERITY_VARIANTS[conflict.severity] || 'warning'}>
            {conflict.severity} severity
          </Badge>
          <Badge variant="default">{conflict.conflict_type.replace(/_/g, ' ')}</Badge>
        </div>

        <Badge variant={conflict.resolution_status === 'open' ? 'warning' : 'success'}>
          {conflict.resolution_status}
        </Badge>
      </div>

      <p className="mt-2 text-sm text-ink-muted">{conflict.explanation}</p>

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {[claimA, claimB].map((claim, idx) => (
          <div
            key={claim?.id || idx}
            className="rounded-xl border border-line bg-canvas p-3.5 text-sm"
          >
            <div className="flex items-center justify-between gap-2 text-xs text-ink-muted">
              <span className="font-semibold text-ink">
                Source {idx === 0 ? 'A' : 'B'}: {claim?.source_title || 'Unknown'}
              </span>
              <Badge variant={claim?.polarity === 'opposes' ? 'danger' : 'success'}>
                {claim?.polarity || 'claim'}
              </Badge>
            </div>
            <p className="mt-2 text-sm text-ink">{claim?.claim_text || 'Claim unavailable'}</p>
            {claim?.verbatim_quote ? (
              <p className="mt-1.5 text-xs italic text-ink-muted">
                &ldquo;{claim.verbatim_quote}&rdquo;
              </p>
            ) : null}
          </div>
        ))}
      </div>

      {canResolve && conflict.resolution_status === 'open' ? (
        <div className="mt-4 flex justify-end gap-2">
          <Button
            size="xs"
            variant="secondary"
            onClick={() => onResolve(conflict.id, 'resolved')}
          >
            <CheckCircle2 className="h-3.5 w-3.5 text-success" />
            <span>Mark Resolved</span>
          </Button>
          <Button
            size="xs"
            variant="subtle"
            onClick={() => onResolve(conflict.id, 'dismissed')}
          >
            <XCircle className="h-3.5 w-3.5" />
            <span>Dismiss</span>
          </Button>
        </div>
      ) : null}
    </Card>
  )
}
