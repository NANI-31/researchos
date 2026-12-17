import * as Dialog from '@radix-ui/react-dialog'
import { ExternalLink, Layers, Loader2, Search, X } from 'lucide-react'
import { useState } from 'react'
import { StatusBadge } from '@/components/common/StatusBadge'

export function SourceDrawer({ source, chunks, loading, onClose }) {
  const [filterText, setFilterText] = useState('')

  const query = filterText.trim().toLowerCase()
  const visibleChunks = query
    ? chunks.filter(
        (c) =>
          c.text.toLowerCase().includes(query) ||
          c.page_or_section.toLowerCase().includes(query),
      )
    : chunks

  return (
    <Dialog.Root
      open={Boolean(source)}
      onOpenChange={(open) => {
        if (!open) {
          setFilterText('')
          onClose?.()
        }
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs" />
        <Dialog.Content className="fixed inset-y-0 right-0 z-50 flex w-full max-w-2xl flex-col border-l border-line bg-surface text-ink shadow-2xl">
          <div className="flex items-start justify-between gap-3 border-b border-line px-6 py-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 shrink-0 text-accent" />
                <Dialog.Title className="truncate text-base font-bold text-ink">
                  {source?.title || 'Indexed Source Chunks'}
                </Dialog.Title>
              </div>
              <Dialog.Description className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-ink-muted">
                <span>
                  {loading
                    ? 'Loading chunks...'
                    : `${visibleChunks.length} of ${chunks.length} chunks`}
                </span>
                {source ? (
                  <>
                    <StatusBadge value={source.reliability_tier} />
                    <StatusBadge value={source.freshness_status} />
                  </>
                ) : null}
              </Dialog.Description>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              {source?.url ? (
                <a
                  href={source.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded-xl border border-line px-2.5 py-1.5 text-xs font-semibold text-ink hover:border-violet-300 hover:text-accent"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  <span>Origin</span>
                </a>
              ) : null}
              <Dialog.Close asChild>
                <button
                  type="button"
                  aria-label="Close source drawer"
                  className="cursor-pointer rounded-lg p-1.5 text-ink-muted hover:bg-elevated hover:text-ink"
                >
                  <X className="h-4 w-4" />
                </button>
              </Dialog.Close>
            </div>
          </div>

          <div className="border-b border-line bg-canvas/60 px-6 py-3">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-ink-muted" />
              <input
                type="text"
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
                placeholder="Filter chunks by keyword or page/section..."
                className="w-full rounded-xl border border-line bg-surface py-2 pl-9 pr-3 text-sm text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </div>
          </div>

          <div className="custom-scrollbar stable-scrollbar flex-1 space-y-3 overflow-y-auto px-6 py-4">
            {loading ? (
              <div className="flex h-48 items-center justify-center gap-2 text-sm text-ink-muted">
                <Loader2 className="h-4 w-4 animate-spin text-accent" />
                <span>Loading source chunks...</span>
              </div>
            ) : !visibleChunks.length ? (
              <div className="rounded-lg border border-slate-200 bg-canvas p-8 text-center text-sm text-ink-muted">
                {chunks.length ? 'No chunks match your filter.' : 'No chunks indexed for this source.'}
              </div>
            ) : (
              visibleChunks.map((chunk) => (
                <div
                  key={chunk.id}
                  className="rounded-xl border border-line bg-canvas p-4 text-sm"
                >
                  <div className="flex items-center justify-between gap-2 text-xs text-ink-muted">
                    <span className="font-mono font-semibold text-accent">
                      #{chunk.chunk_index} · {chunk.page_or_section}
                    </span>
                    <span className="font-mono">{chunk.token_count} est. tokens</span>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap leading-relaxed text-ink">{chunk.text}</p>
                </div>
              ))
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
