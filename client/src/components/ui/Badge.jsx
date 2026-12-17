import { cn } from '@/lib/cn'

const BADGE_VARIANTS = {
  default: 'border-line bg-elevated text-ink-muted',
  accent: 'border-violet-200 bg-accent-soft text-accent-strong',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  warning: 'border-amber-200 bg-amber-50 text-amber-700',
  danger: 'border-rose-200 bg-rose-50 text-rose-700',
}

export function Badge({ variant = 'default', className = '', children }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide',
        BADGE_VARIANTS[variant] || BADGE_VARIANTS.default,
        className,
      )}
    >
      {children}
    </span>
  )
}
