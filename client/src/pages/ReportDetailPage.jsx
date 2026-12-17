import * as Dialog from '@radix-ui/react-dialog'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileText,
  HelpCircle,
  Quote,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, useParams } from 'react-router'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ReportSectionView } from '@/components/reports/ReportSectionView'
import { VerifyModal } from '@/components/reports/VerifyModal'
import { VersionHistoryList } from '@/components/reports/VersionHistoryList'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardTitle } from '@/components/ui/Card'
import { ROLES } from '@/config/constants'
import { apiClient } from '@/lib/apiClient'
import { fetchReportDetail, verifyReport } from '@/store/slices/reportsSlice'

export default function ReportDetailPage() {
  const { reportId } = useParams()
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { current: report, loading, verifying, error } = useSelector((state) => state.reports)

  const [selectedVersionNum, setSelectedVersionNum] = useState(null)
  const [selectedCitation, setSelectedCitation] = useState(null)
  const [verifyOpen, setVerifyOpen] = useState(false)

  useEffect(() => {
    if (reportId) {
      dispatch(fetchReportDetail(reportId))
    }
  }, [dispatch, reportId])

  const versions = report?.versions || []
  const activeVersion =
    versions.find((v) => v.version === selectedVersionNum) || versions[0] || null
  const canVerify = user?.role === ROLES.ADMIN || user?.role === ROLES.REVIEWER

  const handleExport = async (format) => {
    if (!report || !activeVersion) return
    const res = await apiClient.get(`/reports/${report.id}/export`, {
      params: { format, version: activeVersion.version },
      responseType: 'blob',
    })
    const ext = format === 'json' ? 'json' : 'md'
    const url = window.URL.createObjectURL(res.data)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `researchos-report-v${activeVersion.version}.${ext}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  }

  const handleVerifySubmit = async ({ status, note }) => {
    const res = await dispatch(verifyReport({ reportId: report.id, status, note }))
    return verifyReport.fulfilled.match(res)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <Link
            to={report ? `/workspaces/${report.workspace_id}` : '/workspaces'}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-accent"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Workspace</span>
          </Link>

          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="font-serif text-3xl font-bold tracking-tight text-ink">
              {activeVersion?.title || report?.title || 'Research Report'}
            </h1>
            {activeVersion ? <StatusBadge value={activeVersion.verification_status} /> : null}
          </div>

          {activeVersion ? (
            <div className="mt-2 flex flex-wrap items-center gap-2 font-mono text-xs text-ink-muted">
              <Badge variant="accent">v{activeVersion.version}</Badge>
              <span>
                {activeVersion.citation_audit.verified_count}/
                {activeVersion.citation_audit.total_assertions} verified assertions
              </span>
              <span>·</span>
              <span>
                {activeVersion.citation_audit.dropped_unsupported_count} unsupported dropped
              </span>
              <Link
                to={`/runs/${activeVersion.run_id}`}
                className="font-sans font-semibold text-accent hover:underline"
              >
                Inspect Run Trace
              </Link>
            </div>
          ) : null}
        </div>

        {activeVersion ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="secondary" size="sm" onClick={() => handleExport('markdown')}>
              <Download className="h-4 w-4" />
              <span>Export .md</span>
            </Button>
            <Button variant="secondary" size="sm" onClick={() => handleExport('json')}>
              <Download className="h-4 w-4" />
              <span>Export .json</span>
            </Button>
            {canVerify && activeVersion.version === report?.latest_version ? (
              <Button size="sm" onClick={() => setVerifyOpen(true)}>
                <ShieldCheck className="h-4 w-4" />
                <span>Verify Report</span>
              </Button>
            ) : null}
          </div>
        ) : null}
      </div>

      {error ? (
        <Card className="border-rose-200 bg-rose-50 text-sm font-medium text-rose-700">{error}</Card>
      ) : null}

      {loading && !report ? (
        <Card className="py-12 text-center text-sm text-ink-muted">Loading report...</Card>
      ) : activeVersion ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-5 lg:col-span-8">
            <Card>
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="font-serif text-xl font-bold">Executive Summary</CardTitle>
                <span className="inline-flex items-center gap-1 font-mono text-xs font-semibold text-success">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Precision {Math.round((activeVersion.citation_audit.citation_precision || 0) * 100)}%
                </span>
              </div>
              <p className="mt-2.5 text-sm leading-relaxed text-ink">
                {activeVersion.executive_summary}
              </p>
              {activeVersion.verification_note ? (
                <div className="mt-3 rounded-xl border border-violet-200 bg-accent-soft/60 px-3.5 py-2.5 text-xs text-accent-strong">
                  <strong>Reviewer Note:</strong> {activeVersion.verification_note}
                </div>
              ) : null}
            </Card>

            {activeVersion.sections.map((section, idx) => (
              <ReportSectionView
                key={`${section.heading}-${idx}`}
                section={section}
                onSelectCitation={setSelectedCitation}
              />
            ))}
          </div>

          <aside className="space-y-5 lg:col-span-4">
            <VersionHistoryList
              versions={versions}
              activeVersion={activeVersion.version}
              onSelectVersion={setSelectedVersionNum}
            />

            <Card className="p-5">
              <div className="flex items-center gap-2">
                <HelpCircle className="h-4 w-4 text-accent" />
                <CardTitle>Research Gaps</CardTitle>
              </div>
              {activeVersion.research_gaps?.length ? (
                <ul className="mt-3 space-y-2 text-sm text-ink-muted">
                  {activeVersion.research_gaps.map((gap, i) => (
                    <li key={i} className="rounded-xl border border-line bg-canvas p-3">
                      {gap}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-ink-muted">No uncovered subtopic gaps reported.</p>
              )}
            </Card>

            <Card className="p-5">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-warning" />
                <CardTitle>Uncertainty &amp; Freshness</CardTitle>
              </div>
              {activeVersion.uncertainty_notes?.length ? (
                <ul className="mt-3 space-y-2 text-sm text-amber-900">
                  {activeVersion.uncertainty_notes.map((note, i) => (
                    <li
                      key={i}
                      className="rounded-lg border border-amber-200 bg-amber-50 p-3"
                    >
                      {note}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-ink-muted">
                  All cited sources are within the workspace freshness window.
                </p>
              )}
            </Card>
          </aside>
        </div>
      ) : null}

      <Dialog.Root
        open={Boolean(selectedCitation)}
        onOpenChange={(open) => {
          if (!open) setSelectedCitation(null)
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs" />
          <Dialog.Content className="fixed inset-y-0 right-0 z-50 flex w-full max-w-lg flex-col border-l border-line bg-surface p-6 text-ink shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-line pb-4">
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-accent" />
                <Dialog.Title className="text-base font-bold text-ink">
                  Verified Citation Evidence
                </Dialog.Title>
              </div>
              <Dialog.Close asChild>
                <button
                  type="button"
                  aria-label="Close citation drawer"
                  className="cursor-pointer rounded-lg p-1 text-ink-muted hover:bg-elevated hover:text-ink"
                >
                  <X className="h-4 w-4" />
                </button>
              </Dialog.Close>
            </div>

            {selectedCitation ? (
              <div className="mt-5 space-y-4 text-sm">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
                    Source Document
                  </p>
                  <p className="mt-1 font-semibold text-ink">{selectedCitation.source_title}</p>
                  <p className="mt-0.5 font-mono text-xs text-accent">
                    {selectedCitation.page_or_section}
                  </p>
                </div>

                <div className="rounded-xl border border-line bg-canvas p-4">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-ink-muted">
                    <Quote className="h-3.5 w-3.5 text-accent" />
                    <span>Verbatim Supporting Quote</span>
                  </div>
                  <blockquote className="mt-2 border-l-2 border-violet-300 pl-3 font-serif text-base italic leading-relaxed text-ink">
                    &ldquo;{selectedCitation.verbatim_quote}&rdquo;
                  </blockquote>
                </div>

                <div className="rounded-xl border border-line bg-canvas p-3 font-mono text-xs text-ink-muted">
                  <p>source_id: {selectedCitation.source_id}</p>
                  <p>chunk_id: {selectedCitation.chunk_id}</p>
                  <p>claim_id: {selectedCitation.claim_id}</p>
                </div>
              </div>
            ) : null}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <VerifyModal
        open={verifyOpen}
        onOpenChange={setVerifyOpen}
        onSubmit={handleVerifySubmit}
        verifying={verifying}
      />
    </div>
  )
}
