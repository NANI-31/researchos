import { Globe, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Card, CardDescription, CardTitle } from '@/components/ui/Card'

export function UrlIngestForm({ onIngestUrl, ingesting }) {
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!url.trim()) return
    const ok = await onIngestUrl({ url: url.trim(), title: title.trim() })
    if (ok) {
      setUrl('')
      setTitle('')
    }
  }

  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div>
          <CardTitle>Ingest Public Web Article or PDF URL</CardTitle>
          <CardDescription>
            Extracts readable article content or remote PDFs with SSRF protection.
          </CardDescription>
        </div>
        <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
          <ShieldCheck className="h-3 w-3" />
          SSRF Guard
        </span>
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        <label className="block space-y-1 text-sm font-semibold text-ink">
          <span>Public URL</span>
          <input
            type="url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://arxiv.org/abs/2312.10997"
            className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
          />
        </label>

        <label className="block space-y-1 text-sm font-semibold text-ink">
          <span>Custom Title (optional)</span>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Leave blank to extract page title automatically"
            className="w-full rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
          />
        </label>

        <div className="flex justify-end pt-1">
          <Button type="submit" size="sm" disabled={!url.trim() || ingesting}>
            <Globe className="h-4 w-4" />
            <span>{ingesting ? 'Fetching & Indexing...' : 'Ingest URL'}</span>
          </Button>
        </div>
      </form>
    </Card>
  )
}
