import { cn } from '@/lib/cn'

const VARIANT_CLASSES = {
  primary: 'bg-accent text-white shadow-xs hover:bg-accent-strong',
  secondary:
    'border border-line bg-surface text-ink hover:border-violet-300 hover:bg-accent-soft/50 hover:text-accent',
  subtle: 'border border-line bg-elevated text-ink-muted hover:border-violet-200 hover:text-ink',
  danger: 'border border-rose-200 bg-rose-50 text-danger hover:bg-rose-100',
  ghost: 'text-ink-muted hover:bg-elevated hover:text-ink',
}

const SIZE_CLASSES = {
  xs: 'rounded-lg px-2.5 py-1 text-xs',
  sm: 'rounded-xl px-3.5 py-1.5 text-sm',
  md: 'rounded-xl px-4 py-2 text-sm',
  lg: 'rounded-xl px-4 py-2.5 text-base',
  icon: 'h-9 w-9 rounded-xl p-0',
}

export function Button({
  variant = 'primary',
  size = 'md',
  type = 'button',
  className = '',
  children,
  ...props
}) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex cursor-pointer items-center justify-center gap-1.5 font-semibold transition disabled:cursor-not-allowed disabled:opacity-55',
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary,
        SIZE_CLASSES[size] || SIZE_CLASSES.md,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}
