import * as Dialog from '@radix-ui/react-dialog'
import { CheckCircle2, ShieldCheck, X, XCircle } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'

export function VerifyModal({ open, onOpenChange, onSubmit, verifying }) {
  const [status, setStatus] = useState('verified')
  const [note, setNote] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    const ok = await onSubmit({ status, note })
    if (ok) {
      setNote('')
      onOpenChange(false)
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-line bg-surface p-6 text-ink shadow-2xl">
          <div className="flex items-start justify-between gap-3 border-b border-line pb-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-accent" />
              <Dialog.Title className="text-base font-bold text-ink">
                Human Verification Sign-Off
              </Dialog.Title>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close verification modal"
                className="cursor-pointer rounded-lg p-1 text-ink-muted hover:bg-elevated hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            </Dialog.Close>
          </div>

          <form onSubmit={handleSubmit} className="mt-4 space-y-4">
            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => setStatus('verified')}
                className={`flex cursor-pointer items-center justify-center gap-1.5 rounded-lg border px-3 py-2.5 text-sm font-semibold transition ${
                  status === 'verified'
                    ? 'border-emerald-300 bg-emerald-50 text-emerald-800'
                    : 'border-slate-200 bg-canvas text-ink-muted'
                }`}
              >
                <CheckCircle2 className="h-4 w-4 text-success" />
                <span>Verify Report</span>
              </button>

              <button
                type="button"
                onClick={() => setStatus('disputed')}
                className={`flex cursor-pointer items-center justify-center gap-1.5 rounded-lg border px-3 py-2.5 text-sm font-semibold transition ${
                  status === 'disputed'
                    ? 'border-rose-300 bg-rose-50 text-rose-800'
                    : 'border-slate-200 bg-canvas text-ink-muted'
                }`}
              >
                <XCircle className="h-4 w-4 text-danger" />
                <span>Dispute</span>
              </button>
            </div>

            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Reviewer Notes</span>
              <textarea
                rows={3}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Document citation review findings, gaps, or approval notes..."
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <Dialog.Close asChild>
                <Button variant="secondary" size="sm">
                  Cancel
                </Button>
              </Dialog.Close>
              <Button type="submit" size="sm" disabled={verifying}>
                {verifying ? 'Saving...' : 'Submit Review'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
