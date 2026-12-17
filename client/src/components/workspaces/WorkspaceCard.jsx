import { ArrowRight, Clock, FileText, FolderKanban, GitBranch, Scale } from 'lucide-react'
import { Link } from 'react-router'
import { StatusBadge } from '@/components/common/StatusBadge'
import { Card } from '@/components/ui/Card'

export function WorkspaceCard({ workspace }) {
  return (
    <Card className="flex flex-col justify-between transition hover:border-violet-300">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-accent">
            <FolderKanban className="h-4 w-4" />
            <span>{workspace.domain}</span>
          </div>
          <StatusBadge value={workspace.status} />
        </div>

        <h3 className="mt-3 font-serif text-lg font-bold text-ink">{workspace.title}</h3>
        <p className="mt-1.5 line-clamp-2 text-sm leading-relaxed text-ink-muted">
          {workspace.research_question}
        </p>
      </div>

      <div className="mt-5 border-t border-line pt-4">
        <div className="flex flex-wrap items-center gap-4 font-mono text-xs text-ink-muted">
          <span className="inline-flex items-center gap-1">
            <FileText className="h-3.5 w-3.5 text-accent" />
            {workspace.source_count} sources
          </span>
          <span className="inline-flex items-center gap-1">
            <Scale className="h-3.5 w-3.5 text-emerald-600" />
            {workspace.claim_count} claims
          </span>
          <span className="inline-flex items-center gap-1">
            <GitBranch className="h-3.5 w-3.5 text-amber-600" />
            {workspace.open_contradiction_count} conflicts
          </span>
        </div>

        <div className="mt-4 flex items-center justify-between">
          <span className="inline-flex items-center gap-1 text-xs text-ink-muted">
            <Clock className="h-3.5 w-3.5" />
            Freshness: {workspace.freshness_window_days}d
          </span>

          <Link
            to={`/workspaces/${workspace.id}`}
            className="inline-flex items-center gap-1 text-sm font-semibold text-accent hover:underline"
          >
            <span>Open Studio</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </Card>
  )
}
