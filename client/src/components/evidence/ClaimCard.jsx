import { CheckCircle2, Quote, ShieldAlert, XCircle } from 'lucide-react'
import { StatusBadge } from '@/components/common/StatusBadge'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'

const POLARITY_VARIANTS = {
  supports: 'success',
  opposes: 'danger',
  neutral: 'default',
}

export function ClaimCard({ claim, canVerify, onVerify }) {
  return (
    <div className="rounded-2xl border border-line bg-surface p-4 shadow-2xs">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={POLARITY_VARIANTS[claim.polarity] || 'default'}>{claim.polarity}</Badge>
          <Badge variant={claim.verified_citation ? 'success' : 'danger'}>
            {claim.verified_citation ? 'Quote Verified' : 'Unverified Citation'}
          </Badge>
          <StatusBadge value={claim.verification_status} />
          <span className="font-mono text-xs text-ink-muted">
            conf {Math.round((claim.confidence || 0) * 100)}%
          </span>
        </div>

        <span className="text-xs font-medium text-ink-muted">{claim.subtopic}</span>
      </div>

      <p className="mt-2.5 text-sm font-medium leading-relaxed text-ink">{claim.claim_text}</p>

      <div className="mt-3 rounded-xl border border-line bg-canvas p-3">
        <div className="flex items-center justify-between gap-2 text-xs text-ink-muted">
          <span className="inline-flex items-center gap-1 font-semibold text-ink">
            <Quote className="h-3.5 w-3.5 text-accent" />
            {claim.source_title || 'Source'}
          </span>
          <span className="font-mono text-accent">{claim.page_or_section}</span>
        </div>
        <blockquote className="mt-1.5 border-l-2 border-violet-300 pl-3 font-serif text-sm italic leading-relaxed text-ink-muted">
          &ldquo;{claim.verbatim_quote}&rdquo;
        </blockquote>
      </div>

      {canVerify ? (
        <div className="mt-3 flex items-center justify-end gap-2">
          <Button
            size="xs"
            variant="secondary"
            disabled={claim.verification_status === 'verified'}
            onClick={() => onVerify(claim.id, 'verified')}
          >
            <CheckCircle2 className="h-3.5 w-3.5 text-success" />
            <span>Verify Claim</span>
          </Button>
          <Button
            size="xs"
            variant="danger"
            disabled={claim.verification_status === 'disputed'}
            onClick={() => onVerify(claim.id, 'disputed')}
          >
            {claim.verification_status === 'disputed' ? (
              <ShieldAlert className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            <span>Dispute</span>
          </Button>
        </div>
      ) : null}
    </div>
  )
}
