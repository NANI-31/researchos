import { cn } from '@/lib/cn'

export function Card({ className = '', children, ...props }) {
  return (
    <section
      className={cn(
        'rounded-2xl border border-line bg-surface p-5 shadow-[0_1px_3px_rgba(22,19,43,0.03)] sm:p-6',
        className,
      )}
      {...props}
    >
      {children}
    </section>
  )
}

export function CardTitle({ className = '', children }) {
  return <h2 className={cn('text-base font-semibold tracking-tight text-ink', className)}>{children}</h2>
}

export function CardDescription({ className = '', children }) {
  return <p className={cn('mt-1 text-sm text-ink-muted', className)}>{children}</p>
}
