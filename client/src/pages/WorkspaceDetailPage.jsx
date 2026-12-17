import * as Tabs from '@radix-ui/react-tabs'
import {
  ArrowLeft,
  BookOpen,
  FilePlus2,
  FolderOpen,
  Play,
  Search,
  Sparkles,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { StatusBadge } from '@/components/common/StatusBadge'
import { AcademicSearchPanel } from '@/components/sources/AcademicSearchPanel'
import { PdfUploadTab } from '@/components/sources/PdfUploadTab'
import { SourceDrawer } from '@/components/sources/SourceDrawer'
import { SourceTable } from '@/components/sources/SourceTable'
import { UrlIngestForm } from '@/components/sources/UrlIngestForm'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { ROLES } from '@/config/constants'
import { useTaskPolling } from '@/hooks/useTaskPolling'
import { cn } from '@/lib/cn'
import {
  fetchWorkspaceRuns,
  searchWorkspaceEvidence,
  startResearchRun,
} from '@/store/slices/researchSlice'
import {
  clearSourceChunks,
  clearSourcesError,
  deleteSource,
  fetchSourceChunks,
  fetchWorkspaceSources,
  importAcademicSource,
  ingestUrlSource,
  searchAcademicConnectors,
  uploadPdfSource,
} from '@/store/slices/sourcesSlice'
import { fetchWorkspaceDetail } from '@/store/slices/workspacesSlice'

const VALID_TABS = new Set(['sources', 'search', 'ingest'])

export default function WorkspaceDetailPage() {
  const { workspaceId } = useParams()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const dispatch = useDispatch()

  const { user } = useSelector((state) => state.auth)
  const { current: workspace, loading: wsLoading } = useSelector((state) => state.workspaces)
  const {
    items: sources,
    chunks,
    chunksLoading,
    ingesting,
    connectorResults,
    connectorSearching,
    importingId,
    tasksBySourceId,
    error: sourceError,
  } = useSelector((state) => state.sources)
  const {
    searchResult,
    searching,
    runs,
    launching,
    error: researchError,
  } = useSelector((state) => state.research)

  const [inspectedSource, setInspectedSource] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')

  const rawTab = searchParams.get('tab') || 'sources'
  const activeTab = VALID_TABS.has(rawTab) ? rawTab : 'sources'
  const canEdit = user?.role === ROLES.ADMIN || user?.role === ROLES.RESEARCHER

  useTaskPolling(workspaceId)

  useEffect(() => {
    if (!workspaceId) return
    dispatch(fetchWorkspaceDetail(workspaceId))
    dispatch(fetchWorkspaceSources(workspaceId))
    dispatch(fetchWorkspaceRuns(workspaceId))
  }, [dispatch, workspaceId])

  const handleTabChange = (nextTab) => {
    if (nextTab === 'sources') {
      setSearchParams({}, { replace: true })
    } else {
      setSearchParams({ tab: nextTab }, { replace: true })
    }
  }

  const handleInspectChunks = (src) => {
    setInspectedSource(src)
    dispatch(fetchSourceChunks(src.id))
  }

  const handleCloseDrawer = () => {
    setInspectedSource(null)
    dispatch(clearSourceChunks())
  }

  const handleUploadPdf = async (file) => {
    const res = await dispatch(uploadPdfSource({ workspaceId, file }))
    if (uploadPdfSource.fulfilled.match(res)) {
      handleTabChange('sources')
      return true
    }
    return false
  }

  const handleIngestUrl = async ({ url, title }) => {
    const res = await dispatch(ingestUrlSource({ workspaceId, url, title }))
    if (ingestUrlSource.fulfilled.match(res)) {
      handleTabChange('sources')
      return true
    }
    return false
  }

  const handleImportAcademic = async (item) => {
    const res = await dispatch(importAcademicSource({ workspaceId, item }))
    return importAcademicSource.fulfilled.match(res)
  }

  const handleSemanticSearch = (e) => {
    e.preventDefault()
    if (searchQuery.trim().length < 2) return
    dispatch(
      searchWorkspaceEvidence({
        workspaceId,
        payload: { query: searchQuery.trim(), top_k: 8, max_per_source: 3 },
      }),
    )
  }

  const handleLaunchRun = async () => {
    const res = await dispatch(startResearchRun({ workspaceId, useLlm: true }))
    if (startResearchRun.fulfilled.match(res) && res.payload?.id) {
      navigate(`/runs/${res.payload.id}`)
    }
  }

  const readyCount = sources.filter((s) => s.status === 'ready').length
  const existingExternalIds = new Set(sources.map((s) => s.external_id).filter(Boolean))
  const combinedError = sourceError || researchError

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <Link
            to="/workspaces"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-accent"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Workspaces</span>
          </Link>

          <h1 className="mt-2 font-serif text-3xl font-bold tracking-tight text-ink">
            {workspace?.title || (wsLoading ? 'Loading workspace...' : 'Research Workspace')}
          </h1>

          {workspace ? (
            <>
              <p className="mt-1 text-sm text-ink-muted">{workspace.research_question}</p>
              <div className="mt-2.5 flex flex-wrap items-center gap-2">
                <Badge variant="accent">{workspace.domain}</Badge>
                <StatusBadge value={workspace.status} />
                <span className="font-mono text-xs text-ink-muted">
                  {readyCount}/{sources.length} sources ready · {runs.length} run(s)
                </span>
              </div>
            </>
          ) : null}
        </div>

        <div className="flex shrink-0 items-center gap-2.5">
          {canEdit ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => handleTabChange('ingest')}>
                <FilePlus2 className="h-4 w-4" />
                <span>Add Sources</span>
              </Button>
              <Button
                size="sm"
                disabled={readyCount === 0 || launching}
                onClick={handleLaunchRun}
              >
                <Play className="h-4 w-4" />
                <span>{launching ? 'Launching...' : 'Run Synthesis'}</span>
              </Button>
            </>
          ) : null}
        </div>
      </div>

      {combinedError ? (
        <div className="flex items-center justify-between rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
          <span>{combinedError}</span>
          <button
            type="button"
            onClick={() => dispatch(clearSourcesError())}
            className="cursor-pointer text-xs font-semibold underline"
          >
            Dismiss
          </button>
        </div>
      ) : null}

      {runs.length > 0 ? (
        <Card className="p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-ink">
              <Sparkles className="h-4 w-4 text-accent" />
              <span>Latest Synthesis Run</span>
              <StatusBadge value={runs[0].status} />
            </div>
            <div className="flex flex-wrap items-center gap-3 font-mono text-xs text-ink-muted">
              <span>Stage: {runs[0].current_stage}</span>
              <span>Coverage: {Math.round((runs[0].coverage_score || 0) * 100)}%</span>
              <Link
                to={`/runs/${runs[0].id}`}
                className="font-sans text-xs font-semibold text-accent hover:underline"
              >
                Live Trace →
              </Link>
              {runs[0].report_id ? (
                <Link
                  to={`/reports/${runs[0].report_id}`}
                  className="rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-sans text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                >
                  Open Report v{workspace?.latest_report_version || 1}
                </Link>
              ) : null}
            </div>
          </div>
        </Card>
      ) : null}

      <Tabs.Root value={activeTab} onValueChange={handleTabChange}>
        <Tabs.List className="inline-flex flex-wrap gap-1 rounded-xl border border-line bg-elevated p-1">
          <Tabs.Trigger
            value="sources"
            className={cn(
              'inline-flex cursor-pointer items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold transition',
              activeTab === 'sources'
                ? 'bg-surface text-accent shadow-xs'
                : 'text-ink-muted hover:text-ink',
            )}
          >
            <FolderOpen className="h-4 w-4" />
            <span>Sources &amp; Evidence</span>
            <Badge variant="default">{sources.length}</Badge>
          </Tabs.Trigger>

          <Tabs.Trigger
            value="search"
            className={cn(
              'inline-flex cursor-pointer items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold transition',
              activeTab === 'search'
                ? 'bg-surface text-accent shadow-xs'
                : 'text-ink-muted hover:text-ink',
            )}
          >
            <Search className="h-4 w-4" />
            <span>Semantic Search (MMR)</span>
          </Tabs.Trigger>

          {canEdit ? (
            <Tabs.Trigger
              value="ingest"
              className={cn(
                'inline-flex cursor-pointer items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold transition',
                activeTab === 'ingest'
                  ? 'bg-surface text-accent shadow-xs'
                  : 'text-ink-muted hover:text-ink',
              )}
            >
              <BookOpen className="h-4 w-4" />
              <span>Add Sources</span>
            </Tabs.Trigger>
          ) : null}
        </Tabs.List>

        <Tabs.Content value="sources" className="pt-5">
          <SourceTable
            sources={sources}
            tasksBySourceId={tasksBySourceId}
            canEdit={canEdit}
            onInspectChunks={handleInspectChunks}
            onDeleteSource={(sourceId) => dispatch(deleteSource(sourceId))}
          />
        </Tabs.Content>

        <Tabs.Content value="search" className="space-y-5 pt-5">
          <Card>
            <form onSubmit={handleSemanticSearch} className="flex flex-col gap-3 sm:flex-row">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-ink-muted" />
                <input
                  type="text"
                  required
                  minLength={2}
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Query across workspace sources with cross-source MMR diversity..."
                  className="w-full rounded-xl border border-line bg-surface py-2 pl-9 pr-3 text-sm text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
                />
              </div>
              <Button type="submit" size="sm" disabled={searching || searchQuery.trim().length < 2}>
                {searching ? 'Searching...' : 'Search Evidence'}
              </Button>
            </form>

            {searchResult ? (
              <div className="mt-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
                  <span>
                    Found <strong className="text-ink">{searchResult.hits.length}</strong> chunks
                    across{' '}
                    <strong className="text-ink">{searchResult.unique_source_count}</strong> distinct
                    source(s)
                  </span>
                  <span className="font-mono">{searchResult.retrieval_mode}</span>
                </div>

                {searchResult.hits.length === 0 ? (
                  <p className="rounded-lg border border-slate-200 bg-canvas p-6 text-center text-sm text-ink-muted">
                    No matching chunks found. Ensure at least one source is ready.
                  </p>
                ) : (
                  searchResult.hits.map((hit) => (
                    <div
                      key={hit.chunk_id}
                      className="rounded-xl border border-line bg-canvas p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-ink">{hit.source_title}</span>
                          <StatusBadge value={hit.reliability_tier} />
                          <StatusBadge value={hit.freshness_status} />
                        </div>
                        <span className="font-mono text-xs font-semibold text-accent">
                          score {hit.score.toFixed(3)} · {hit.page_or_section}
                        </span>
                      </div>
                      <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-ink">
                        {hit.text}
                      </p>
                    </div>
                  ))
                )}
              </div>
            ) : null}
          </Card>
        </Tabs.Content>

        {canEdit ? (
          <Tabs.Content value="ingest" className="space-y-5 pt-5">
            <AcademicSearchPanel
              results={connectorResults}
              searching={connectorSearching}
              importingId={importingId}
              existingExternalIds={existingExternalIds}
              onSearch={(params) => dispatch(searchAcademicConnectors(params))}
              onImport={handleImportAcademic}
            />

            <div className="grid gap-5 lg:grid-cols-2">
              <PdfUploadTab onUpload={handleUploadPdf} uploading={ingesting} />
              <UrlIngestForm onIngestUrl={handleIngestUrl} ingesting={ingesting} />
            </div>
          </Tabs.Content>
        ) : null}
      </Tabs.Root>

      <SourceDrawer
        source={inspectedSource}
        chunks={chunks}
        loading={chunksLoading}
        onClose={handleCloseDrawer}
      />
    </div>
  )
}
