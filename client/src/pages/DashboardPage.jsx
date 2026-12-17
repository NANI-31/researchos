import { AlertTriangle, BookOpen, FileText, FolderKanban, Plus, Scale } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link } from 'react-router'
import { EmptyState } from '@/components/common/EmptyState'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { CreateWorkspaceModal } from '@/components/workspaces/CreateWorkspaceModal'
import { WorkspaceCard } from '@/components/workspaces/WorkspaceCard'
import { ROLES } from '@/config/constants'
import { createWorkspace, fetchWorkspaces } from '@/store/slices/workspacesSlice'

export default function DashboardPage() {
  const dispatch = useDispatch()
  const { user, organization } = useSelector((state) => state.auth)
  const { items: workspaces, loading, creating } = useSelector((state) => state.workspaces)
  const [modalOpen, setModalOpen] = useState(false)

  useEffect(() => {
    dispatch(fetchWorkspaces())
  }, [dispatch])

  const canCreate = user?.role === ROLES.ADMIN || user?.role === ROLES.RESEARCHER
  const totalSources = workspaces.reduce((sum, w) => sum + (w.source_count || 0), 0)
  const totalClaims = workspaces.reduce((sum, w) => sum + (w.claim_count || 0), 0)
  const totalConflicts = workspaces.reduce((sum, w) => sum + (w.open_contradiction_count || 0), 0)

  const handleCreate = async (payload) => {
    const res = await dispatch(createWorkspace(payload))
    return createWorkspace.fulfilled.match(res)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl font-bold tracking-tight text-ink">
            {organization?.name || 'ResearchOS'} Overview
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            Evidence-grounded workspaces, multi-source ingestion, and citation verification metrics.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Link to="/workspaces">
            <Button variant="secondary" size="sm">
              View All Workspaces
            </Button>
          </Link>
          {canCreate ? (
            <Button size="sm" onClick={() => setModalOpen(true)}>
              <Plus className="h-4 w-4" />
              <span>New Workspace</span>
            </Button>
          ) : null}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-ink-muted">
            <span>Workspaces</span>
            <FolderKanban className="h-4 w-4 text-accent" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-ink">{workspaces.length}</p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-ink-muted">
            <span>Indexed Sources</span>
            <FileText className="h-4 w-4 text-accent" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-ink">{totalSources}</p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-ink-muted">
            <span>Verified Claims</span>
            <Scale className="h-4 w-4 text-success" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-ink">{totalClaims}</p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-ink-muted">
            <span>Open Conflicts</span>
            <AlertTriangle className="h-4 w-4 text-warning" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-ink">{totalConflicts}</p>
        </Card>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-ink">Active Research Workspaces</h2>
        </div>

        {loading && workspaces.length === 0 ? (
          <Card className="py-12 text-center text-sm text-ink-muted">Loading workspaces...</Card>
        ) : workspaces.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="No research workspaces yet"
            description="Create your first workspace to upload PDFs, import academic papers, and synthesize evidence-backed reports."
            action={
              canCreate ? (
                <Button size="sm" onClick={() => setModalOpen(true)}>
                  <Plus className="h-4 w-4" />
                  <span>Create Workspace</span>
                </Button>
              ) : null
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {workspaces.slice(0, 6).map((ws) => (
              <WorkspaceCard key={ws.id} workspace={ws} />
            ))}
          </div>
        )}
      </div>

      <CreateWorkspaceModal
        open={modalOpen}
        onOpenChange={setModalOpen}
        onSubmit={handleCreate}
        creating={creating}
      />
    </div>
  )
}
