import * as Dialog from '@radix-ui/react-dialog'
import { FolderPlus, X } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'

export function CreateWorkspaceModal({ open, onOpenChange, onSubmit, creating }) {
  const [form, setForm] = useState({
    title: '',
    research_question: '',
    domain: 'AI Engineering',
    freshness_window_days: 365,
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    const ok = await onSubmit({
      ...form,
      freshness_window_days: Number(form.freshness_window_days) || 365,
    })
    if (ok) {
      setForm({
        title: '',
        research_question: '',
        domain: 'AI Engineering',
        freshness_window_days: 365,
      })
      onOpenChange(false)
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-line bg-surface p-6 text-ink shadow-2xl">
          <div className="flex items-start justify-between gap-3 border-b border-line pb-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-soft text-accent">
                <FolderPlus className="h-4 w-4" />
              </div>
              <div>
                <Dialog.Title className="text-base font-bold text-ink">
                  New Research Workspace
                </Dialog.Title>
                <Dialog.Description className="text-xs text-ink-muted">
                  Isolate sources, vector chunks, contradictions, and report versions by topic.
                </Dialog.Description>
              </div>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close modal"
                className="cursor-pointer rounded-lg p-1 text-ink-muted hover:bg-elevated hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            </Dialog.Close>
          </div>

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Workspace Title</span>
              <input
                type="text"
                required
                minLength={3}
                value={form.title}
                onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
                placeholder="e.g. Multi-Agent RAG Evaluation Benchmarks"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Core Research Question</span>
              <textarea
                required
                minLength={8}
                rows={3}
                value={form.research_question}
                onChange={(e) => setForm((p) => ({ ...p, research_question: e.target.value }))}
                placeholder="What evidence supports or contradicts..."
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1.5 text-sm font-semibold text-ink">
                <span>Domain</span>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={form.domain}
                  onChange={(e) => setForm((p) => ({ ...p, domain: e.target.value }))}
                  className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
                />
              </label>

              <label className="block space-y-1.5 text-sm font-semibold text-ink">
                <span>Freshness Window (days)</span>
                <input
                  type="number"
                  min={30}
                  max={3650}
                  value={form.freshness_window_days}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, freshness_window_days: e.target.value }))
                  }
                  className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 font-mono text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
                />
              </label>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Dialog.Close asChild>
                <Button variant="secondary" size="sm">
                  Cancel
                </Button>
              </Dialog.Close>
              <Button type="submit" size="sm" disabled={creating}>
                {creating ? 'Creating...' : 'Create Workspace'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
