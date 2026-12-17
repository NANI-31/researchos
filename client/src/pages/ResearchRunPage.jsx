import { ArrowLeft, FileCheck2, GitBranch, Scale } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, useParams } from 'react-router'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ClaimCard } from '@/components/evidence/ClaimCard'
import { ContradictionPairCard } from '@/components/evidence/ContradictionPairCard'
import { CoverageMatrix } from '@/components/evidence/CoverageMatrix'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { ResearchRunProgress } from '@/components/workspaces/ResearchRunProgress'
import { ROLES } from '@/config/constants'
import { useResearchStream } from '@/hooks/useResearchStream'
import {
  fetchRunDetail,
  resolveContradiction,
  verifyClaim,
} from '@/store/slices/researchSlice'

export default function ResearchRunPage() {
  const { runId } = useParams()
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { currentRun, loadingRun, error } = useSelector((state) => state.research)
  const [polarityFilter, setPolarityFilter] = useState('all')

  useEffect(() => {
    if (runId) {
      dispatch(fetchRunDetail(runId))
    }
  }, [dispatch, runId])

  useResearchStream(runId, currentRun?.status)

  const canReview = user?.role === ROLES.ADMIN || user?.role === ROLES.REVIEWER
  const rawClaims = currentRun?.claims
  const claims = rawClaims || []
  const contradictions = currentRun?.contradictions || []

  const claimsById = useMemo(
    () => Object.fromEntries((rawClaims || []).map((c) => [c.id, c])),
    [rawClaims],
  )

  const visibleClaims =
    polarityFilter === 'all' ? claims : claims.filter((c) => c.polarity === polarityFilter)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          {currentRun ? (
            <Link
              to={`/workspaces/${currentRun.workspace_id}`}
              className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-accent"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Workspace</span>
            </Link>
          ) : (
            <Link
              to="/workspaces"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-accent"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Workspaces</span>
            </Link>
          )}

          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="font-serif text-3xl font-bold tracking-tight text-ink">
              Research Synthesis Run
            </h1>
            {currentRun ? <StatusBadge value={currentRun.status} /> : null}
          </div>

          {currentRun ? (
            <p className="mt-1 text-sm text-ink-muted">{currentRun.question}</p>
          ) : null}
        </div>

        {currentRun?.report_id ? (
          <Link to={`/reports/${currentRun.report_id}`}>
            <Button size="sm">
              <FileCheck2 className="h-4 w-4" />
              <span>Open Verified Report</span>
            </Button>
          </Link>
        ) : null}
      </div>

      {error ? (
        <Card className="border-rose-200 bg-rose-50 text-sm font-medium text-rose-700">{error}</Card>
      ) : null}

      {currentRun?.error_message ? (
        <Card className="border-rose-200 bg-rose-50 text-sm text-rose-700">
          Run failed: {currentRun.error_message}
        </Card>
      ) : null}

      {loadingRun && !currentRun ? (
        <Card className="py-12 text-center text-sm text-ink-muted">Loading synthesis run...</Card>
      ) : (
        <>
          <ResearchRunProgress run={currentRun} />

          <CoverageMatrix subtopics={currentRun?.subtopics || []} claims={claims} />

          <section className="space-y-3">
            <div className="flex items-center gap-2">
              <GitBranch className="h-4 w-4 text-warning" />
              <h2 className="text-base font-semibold text-ink">Detected Cross-Source Conflicts</h2>
              <Badge variant={contradictions.length ? 'warning' : 'default'}>
                {contradictions.length}
              </Badge>
            </div>

            {contradictions.length === 0 ? (
              <Card className="py-8 text-center text-sm text-ink-muted">
                No cross-source contradictions flagged in this synthesis run.
              </Card>
            ) : (
              <div className="space-y-3">
                {contradictions.map((conflict) => (
                  <ContradictionPairCard
                    key={conflict.id}
                    conflict={conflict}
                    claimsById={claimsById}
                    canResolve={canReview}
                    onResolve={(contradictionId, resolutionStatus) =>
                      dispatch(
                        resolveContradiction({
                          contradictionId,
                          resolutionStatus,
                          note: '',
                        }),
                      )
                    }
                  />
                ))}
              </div>
            )}
          </section>

          <section className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Scale className="h-4 w-4 text-accent" />
                <h2 className="text-base font-semibold text-ink">Extracted Evidence Claims</h2>
                <Badge variant="accent">{visibleClaims.length}</Badge>
              </div>

              <div className="flex gap-1.5">
                {['all', 'supports', 'opposes', 'neutral'].map((pol) => (
                  <button
                    key={pol}
                    type="button"
                    onClick={() => setPolarityFilter(pol)}
                    className={`cursor-pointer rounded-md px-2.5 py-1 text-xs font-semibold capitalize transition ${
                      polarityFilter === pol
                        ? 'bg-accent text-white'
                        : 'border border-line bg-surface text-ink-muted hover:text-ink'
                    }`}
                  >
                    {pol}
                  </button>
                ))}
              </div>
            </div>

            {visibleClaims.length === 0 ? (
              <Card className="py-8 text-center text-sm text-ink-muted">
                No extracted claims match this filter yet.
              </Card>
            ) : (
              <div className="grid gap-3 lg:grid-cols-2">
                {visibleClaims.map((claim) => (
                  <ClaimCard
                    key={claim.id}
                    claim={claim}
                    canVerify={canReview}
                    onVerify={(claimId, status) =>
                      dispatch(verifyClaim({ claimId, status, note: '' }))
                    }
                  />
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
