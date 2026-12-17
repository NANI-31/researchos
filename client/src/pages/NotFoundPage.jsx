import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router'
import { Button } from '@/components/ui/Button'

export default function NotFoundPage() {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center text-center">
      <p className="font-mono text-sm font-bold uppercase tracking-widest text-accent">404</p>
      <h1 className="mt-2 text-2xl font-bold text-ink">Page not found</h1>
      <p className="mt-1 text-sm text-ink-muted">
        The research workspace or route you requested does not exist.
      </p>
      <Link to="/dashboard" className="mt-5">
        <Button size="sm">
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Overview</span>
        </Button>
      </Link>
    </div>
  )
}
