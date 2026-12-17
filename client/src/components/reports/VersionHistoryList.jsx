import { History } from 'lucide-react'
import { StatusBadge } from '@/components/common/StatusBadge'
import { Card, CardTitle } from '@/components/ui/Card'
import { cn } from '@/lib/cn'

export function VersionHistoryList({ versions = [], activeVersion, onSelectVersion }) {
  if (!versions.length) return null

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex items-center gap-2">
        <History className="h-4 w-4 text-accent" />
        <CardTitle>Report Versions</CardTitle>
      </div>

      <div className="mt-3 space-y-2">
        {versions.map((ver) => {
          const isActive = ver.version === activeVersion
          return (
            <button
              key={ver.id}
              type="button"
              onClick={() => onSelectVersion(ver.version)}
              className={cn(
                'flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg border px-3 py-2.5 text-left text-sm transition',
                isActive
                  ? 'border-violet-300 bg-accent-soft/60'
                  : 'border-line bg-canvas hover:border-violet-200',
              )}
            >
              <div>
                <p className="font-mono font-semibold text-ink">Version v{ver.version}</p>
                <p className="text-xs text-ink-muted">
                  {ver.citation_audit?.verified_count || 0}/
                  {ver.citation_audit?.total_assertions || 0} verified citations
                </p>
              </div>
              <StatusBadge value={ver.verification_status} />
            </button>
          )
        })}
      </div>
    </Card>
  )
}
