import { Badge } from '@/components/ui/Badge'
import { Card, CardTitle } from '@/components/ui/Card'

export function CoverageMatrix({ subtopics = [], claims = [] }) {
  if (!subtopics.length) return null

  return (
    <Card>
      <CardTitle>Evidence Coverage Matrix</CardTitle>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-line bg-canvas text-xs font-semibold uppercase tracking-wider text-ink-muted">
              <th className="px-4 py-2.5">Subtopic</th>
              <th className="px-4 py-2.5 text-right">Claims</th>
              <th className="px-4 py-2.5 text-right">Unique Sources</th>
              <th className="px-4 py-2.5">Coverage</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {subtopics.map((topic) => {
              const matched = claims.filter(
                (c) =>
                  c.subtopic.toLowerCase().includes(topic.toLowerCase()) ||
                  topic.toLowerCase().includes(c.subtopic.toLowerCase()),
              )
              const uniqueSources = new Set(matched.map((c) => c.source_id)).size
              const status =
                uniqueSources >= 2 ? 'multi_source' : matched.length >= 1 ? 'single_source' : 'gap'

              return (
                <tr key={topic} className="hover:bg-canvas/60">
                  <td className="px-4 py-3 font-medium text-ink">{topic}</td>
                  <td className="px-4 py-3 text-right font-mono text-ink">{matched.length}</td>
                  <td className="px-4 py-3 text-right font-mono text-ink">{uniqueSources}</td>
                  <td className="px-4 py-3">
                    <Badge
                      variant={
                        status === 'multi_source'
                          ? 'success'
                          : status === 'single_source'
                            ? 'warning'
                            : 'danger'
                      }
                    >
                      {status.replace('_', ' ')}
                    </Badge>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
