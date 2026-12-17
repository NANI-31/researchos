import { BookMarked, Check, Download, Loader2, Search } from 'lucide-react'
import { useState } from 'react'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardDescription, CardTitle } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'

export function AcademicSearchPanel({
  results,
  searching,
  importingId,
  existingExternalIds,
  onSearch,
  onImport,
}) {
  const [query, setQuery] = useState('')
  const [provider, setProvider] = useState('all')

  const handleSubmit = (e) => {
    e.preventDefault()
    if (query.trim().length < 2) return
    onSearch({ q: query.trim(), provider, limit: 5 })
  }

  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div>
          <CardTitle>Search Academic Literature (arXiv · Crossref · OpenAlex)</CardTitle>
          <CardDescription>
            Query live scholarly APIs and import open-access papers or metadata into this workspace.
          </CardDescription>
        </div>
        <BookMarked className="h-5 w-5 shrink-0 text-accent" />
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-ink-muted" />
          <input
            type="text"
            required
            minLength={2}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. retrieval augmented generation evaluation faithfulness"
            className="w-full rounded-xl border border-line bg-surface py-2 pl-9 pr-3 text-sm text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
          />
        </div>

        <Select
          value={provider}
          onValueChange={setProvider}
          className="w-full sm:w-40"
          options={[
            { value: 'all', label: 'All Providers' },
            { value: 'arxiv', label: 'arXiv' },
            { value: 'openalex', label: 'OpenAlex' },
            { value: 'crossref', label: 'Crossref' },
          ]}
        />

        <Button type="submit" size="sm" disabled={searching || query.trim().length < 2}>
          {searching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
          <span>{searching ? 'Searching...' : 'Search Papers'}</span>
        </Button>
      </form>

      {results.length > 0 ? (
        <div className="mt-5 space-y-3">
          {results.map((item) => {
            const alreadyImported = existingExternalIds.has(item.external_id)
            const isImporting = importingId === item.external_id

            return (
              <div
                key={item.external_id}
                className="rounded-xl border border-line bg-canvas p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="accent">{item.provider}</Badge>
                      {item.published_at ? (
                        <span className="font-mono text-xs text-ink-muted">{item.published_at}</span>
                      ) : null}
                      {item.venue ? (
                        <span className="text-xs font-medium text-ink-muted">{item.venue}</span>
                      ) : null}
                      {typeof item.citation_count === 'number' ? (
                        <span className="font-mono text-xs text-ink-muted">
                          {item.citation_count} citations
                        </span>
                      ) : null}
                    </div>
                    <h4 className="mt-1.5 text-sm font-semibold text-ink">{item.title}</h4>
                    {item.authors?.length ? (
                      <p className="mt-0.5 text-xs text-ink-muted">
                        {item.authors.slice(0, 4).join(', ')}
                        {item.authors.length > 4 ? ' et al.' : ''}
                      </p>
                    ) : null}
                    {item.abstract ? (
                      <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-ink-muted">
                        {item.abstract}
                      </p>
                    ) : null}
                  </div>

                  <div className="shrink-0">
                    <Button
                      size="xs"
                      variant={alreadyImported ? 'subtle' : 'primary'}
                      disabled={alreadyImported || isImporting}
                      onClick={() => onImport(item)}
                    >
                      {alreadyImported ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-success" />
                          <span>Imported</span>
                        </>
                      ) : isImporting ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          <span>Importing...</span>
                        </>
                      ) : (
                        <>
                          <Download className="h-3.5 w-3.5" />
                          <span>Import</span>
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      ) : null}
    </Card>
  )
}
