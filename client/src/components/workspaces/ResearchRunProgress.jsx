import { CheckCircle2, Circle, Loader2, XCircle } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { Card, CardTitle } from '@/components/ui/Card'
import { cn } from '@/lib/cn'

const PIPELINE_STAGES = [
  { key: 'decomposing', label: 'Decompose Question' },
  { key: 'retrieving', label: 'MMR Evidence Retrieval' },
  { key: 'extracting', label: 'Extract Claims' },
  { key: 'comparing', label: 'Detect Contradictions' },
  { key: 'synthesizing', label: 'Synthesize Report' },
  { key: 'validating', label: 'Verify Citations' },
]

export function ResearchRunProgress({ run }) {
  if (!run) return null

  const activeIdx = PIPELINE_STAGES.findIndex((s) => s.key === run.current_stage)
  const isCompleted = run.status === 'completed'
  const isFailed = run.status === 'failed'
  const coveragePct = Math.round((run.coverage_score || 0) * 100)

  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <CardTitle>6-Stage LangGraph Research Pipeline</CardTitle>
          <p className="mt-0.5 text-xs text-ink-muted">
            Subtopics decomposed, cross-source MMR chunks retrieved, and citations verified deterministically.
          </p>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <Badge variant={coveragePct >= 75 ? 'success' : 'accent'}>
            Coverage {coveragePct}%
          </Badge>
          {run.tokens_used > 0 ? (
            <Badge variant="default">{run.tokens_used.toLocaleString()} tokens</Badge>
          ) : null}
        </div>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {PIPELINE_STAGES.map((stage, idx) => {
          const timing = run.stage_timings_ms?.[stage.key]
          const stageDone = isCompleted || timing !== undefined || (activeIdx > idx && !isFailed)
          const stageActive = !isCompleted && !isFailed && run.current_stage === stage.key
          const stageFailed = isFailed && run.current_stage === stage.key

          return (
            <div
              key={stage.key}
              className={cn(
                'flex items-center justify-between gap-2 rounded-lg border px-3.5 py-2.5 text-sm',
                stageDone
                  ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900'
                  : stageActive
                    ? 'border-violet-300 bg-accent-soft text-accent-strong'
                    : stageFailed
                      ? 'border-rose-200 bg-rose-50 text-rose-900'
                      : 'border-line bg-canvas text-ink-muted',
              )}
            >
              <div className="flex items-center gap-2">
                {stageDone ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-success" />
                ) : stageActive ? (
                  <Loader2 className="h-4 w-4 shrink-0 animate-spin text-accent" />
                ) : stageFailed ? (
                  <XCircle className="h-4 w-4 shrink-0 text-danger" />
                ) : (
                  <Circle className="h-4 w-4 shrink-0 text-slate-300" />
                )}
                <span className="font-medium">
                  {idx + 1}. {stage.label}
                </span>
              </div>

              {timing !== undefined ? (
                <span className="font-mono text-xs text-ink-muted">{timing}ms</span>
              ) : null}
            </div>
          )
        })}
      </div>

      {run.subtopics?.length > 0 ? (
        <div className="mt-4 border-t border-line pt-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
            Decomposed Subtopics
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {run.subtopics.map((topic) => (
              <span
                key={topic}
                className="rounded-full border border-line bg-canvas px-3 py-1 text-xs font-medium text-ink"
              >
                {topic}
              </span>
            ))}
          </div>
        </div>
      ) : null}
    </Card>
  )
}
