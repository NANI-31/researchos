import { FolderKanban, Plus, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { EmptyState } from '@/components/common/EmptyState'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { CreateWorkspaceModal } from '@/components/workspaces/CreateWorkspaceModal'
import { WorkspaceCard } from '@/components/workspaces/WorkspaceCard'
import { ROLES } from '@/config/constants'
import { createWorkspace, fetchWorkspaces } from '@/store/slices/workspacesSlice'

export default function WorkspacesPage() {
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { items, loading, creating } = useSelector((state) => state.workspaces)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [modalOpen, setModalOpen] = useState(false)

  useEffect(() => {
    dispatch(fetchWorkspaces(statusFilter === 'all' ? '' : statusFilter))
  }, [dispatch, statusFilter])

  const canCreate = user?.role === ROLES.ADMIN || user?.role === ROLES.RESEARCHER
  const query = search.trim().toLowerCase()
  const filtered = query
    ? items.filter(
        (w) =>
          w.title.toLowerCase().includes(query) ||
          w.research_question.toLowerCase().includes(query) ||
          w.domain.toLowerCase().includes(query),
      )
    : items

  const handleCreate = async (payload) => {
    const res = await dispatch(createWorkspace(payload))
    return createWorkspace.fulfilled.match(res)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl font-bold tracking-tight text-ink">
            Research Workspaces
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            Organize sources, MMR semantic search, and LangGraph synthesis runs by research topic.
          </p>
        </div>

        {canCreate ? (
          <Button size="sm" onClick={() => setModalOpen(true)}>
            <Plus className="h-4 w-4" />
            <span>New Workspace</span>
          </Button>
        ) : null}
      </div>

      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-ink-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter workspaces by title, domain, or question..."
              className="w-full rounded-xl border border-line bg-surface py-2 pl-9 pr-3 text-sm text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
            />
          </div>

          <Select
            value={statusFilter}
            onValueChange={setStatusFilter}
            className="w-full sm:w-44"
            options={[
              { value: 'all', label: 'All Statuses' },
              { value: 'active', label: 'Active' },
              { value: 'archived', label: 'Archived' },
            ]}
          />
        </div>
      </Card>

      {loading && items.length === 0 ? (
        <Card className="py-12 text-center text-sm text-ink-muted">Loading workspaces...</Card>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No matching workspaces"
          description="Try clearing your search filter or create a new research workspace."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {filtered.map((ws) => (
            <WorkspaceCard key={ws.id} workspace={ws} />
          ))}
        </div>
      )}

      <CreateWorkspaceModal
        open={modalOpen}
        onOpenChange={setModalOpen}
        onSubmit={handleCreate}
        creating={creating}
      />
    </div>
  )
}
