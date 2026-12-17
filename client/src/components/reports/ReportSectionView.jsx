import { AlertCircle } from 'lucide-react'
import { CitationChip } from '@/components/reports/CitationChip'
import { Card, CardTitle } from '@/components/ui/Card'

export function ReportSectionView({ section, onSelectCitation }) {
  return (
    <Card>
      <CardTitle className="font-serif text-xl font-bold">{section.heading}</CardTitle>
      <div className="mt-4 space-y-4">
        {section.assertions?.length ? (
          section.assertions.map((item, idx) => (
            <div
              key={`${section.heading}-${idx}`}
              className="rounded-xl border border-line bg-canvas p-4"
            >
              <p className="text-sm leading-relaxed text-ink">{item.statement}</p>

              <div className="mt-2.5 flex flex-wrap items-center gap-2">
                {item.citations?.map((cit, cIdx) => (
                  <CitationChip
                    key={`${cit.claim_id}-${cIdx}`}
                    citation={cit}
                    onSelect={onSelectCitation}
                  />
                ))}
              </div>

              {item.uncertainty_note ? (
                <div className="mt-2.5 flex items-start gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                  <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" />
                  <span>{item.uncertainty_note}</span>
                </div>
              ) : null}
            </div>
          ))
        ) : (
          <p className="text-sm text-ink-muted">No verified assertions retained in this section.</p>
        )}
      </div>
    </Card>
  )
}
