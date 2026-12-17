import { ShieldCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { apiClient } from '@/lib/apiClient'

export default function AuditLogsPage() {
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let active = true
    apiClient
      .get('/audit-logs')
      .then((res) => {
        if (active) {
          setLogs(res.data || [])
          setLoading(false)
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.response?.data?.detail || 'Failed to load audit logs.')
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <h1 className="font-serif text-3xl font-bold tracking-tight text-ink">
            Governance Audit Logs
          </h1>
          <p className="text-sm text-ink-muted">
            Immutable organization trail for source ingestion, citation rejections, and report verification.
          </p>
        </div>
      </div>

      {error ? (
        <Card className="border-rose-200 bg-rose-50 text-sm text-rose-700">{error}</Card>
      ) : loading ? (
        <Card className="py-12 text-center text-sm text-ink-muted">Loading audit logs...</Card>
      ) : (
        <Card className="overflow-hidden p-0 sm:p-0">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-line bg-canvas text-xs font-semibold uppercase tracking-wider text-ink-muted">
                  <th className="px-5 py-3">Timestamp</th>
                  <th className="px-5 py-3">Event</th>
                  <th className="px-5 py-3">Workspace</th>
                  <th className="px-5 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-canvas/60">
                    <td className="whitespace-nowrap px-5 py-3.5 font-mono text-xs text-ink-muted">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3.5">
                      <Badge variant={log.event_type.includes('rejected') ? 'warning' : 'accent'}>
                        {log.event_type}
                      </Badge>
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs text-ink-muted">
                      {log.workspace_id || '—'}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs text-ink">
                      {JSON.stringify(log.details)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  )
}
