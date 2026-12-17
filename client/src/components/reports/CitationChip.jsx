import { FileText } from 'lucide-react'

export function CitationChip({ citation, onSelect }) {
  return (
    <button
      type="button"
      onClick={() => onSelect?.(citation)}
      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-violet-200 bg-accent-soft px-2.5 py-0.5 font-mono text-xs font-semibold text-accent-strong transition hover:border-violet-300 hover:bg-violet-200/70"
    >
      <FileText className="h-3 w-3 shrink-0" />
      <span className="max-w-[200px] truncate">{citation.source_title}</span>
      <span>· {citation.page_or_section}</span>
    </button>
  )
}
