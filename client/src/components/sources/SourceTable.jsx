import { ExternalLink, Layers, Trash2 } from 'lucide-react'
import { StatusBadge } from '@/components/common/StatusBadge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Tooltip } from '@/components/ui/Tooltip'

export function SourceTable({
  sources,
  tasksBySourceId,
  canEdit,
  onInspectChunks,
  onDeleteSource,
}) {
  if (!sources.length) {
    return (
      <Card className="py-12 text-center text-sm text-ink-muted">
        No sources in this workspace yet. Switch to the <strong className="text-ink">Add Sources</strong> tab to upload a PDF, ingest a webpage, or import papers from arXiv, Crossref, or OpenAlex.
      </Card>
    )
  }

  return (
    <Card className="overflow-hidden p-0 sm:p-0">
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-line bg-canvas text-xs font-semibold uppercase tracking-wider text-ink-muted">
              <th className="px-5 py-3">Source</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Credibility</th>
              <th className="px-4 py-3">Freshness</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Chunks</th>
              <th className="px-5 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {sources.map((src) => {
              const liveTask = tasksBySourceId[src.id]
              const displayStatus = liveTask?.status === 'running' ? 'processing' : src.status

              return (
                <tr key={src.id} className="hover:bg-canvas/60">
                  <td className="max-w-xs px-5 py-3.5">
                    <div className="flex items-start gap-2">
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-ink" title={src.title}>
                          {src.title}
                        </p>
                        <p className="mt-0.5 truncate text-xs text-ink-muted">
                          {src.venue || src.source_type}
                          {src.published_at ? ` · ${src.published_at}` : ''}
                        </p>
                      </div>
                      {src.url ? (
                        <a
                          href={src.url}
                          target="_blank"
                          rel="noreferrer"
                          aria-label="Open external source URL"
                          className="mt-0.5 shrink-0 text-ink-muted hover:text-accent"
                        >
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      ) : null}
                    </div>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs uppercase text-ink-muted">
                    {src.source_type}
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge value={src.reliability_tier} />
                      <span className="font-mono text-xs text-ink-muted">
                        {src.reliability_score.toFixed(2)}
                      </span>
                    </div>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <StatusBadge value={src.freshness_status} />
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <div className="flex items-center gap-2">
                      <StatusBadge value={displayStatus} />
                      {liveTask && liveTask.status === 'running' ? (
                        <span className="font-mono text-xs text-accent">
                          {liveTask.progress_pct}%
                        </span>
                      ) : null}
                    </div>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-sm font-semibold text-ink">
                    {src.chunk_count}
                  </td>

                  <td className="whitespace-nowrap px-5 py-3.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <Tooltip content="Inspect extracted chunks">
                        <Button
                          variant="secondary"
                          size="xs"
                          disabled={src.status !== 'ready'}
                          onClick={() => onInspectChunks(src)}
                        >
                          <Layers className="h-3.5 w-3.5" />
                          <span>Chunks</span>
                        </Button>
                      </Tooltip>

                      {canEdit ? (
                        <Tooltip content="Delete source and chunks">
                          <Button
                            variant="danger"
                            size="xs"
                            aria-label={`Delete ${src.title}`}
                            onClick={() => onDeleteSource(src.id)}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </Tooltip>
                      ) : null}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
