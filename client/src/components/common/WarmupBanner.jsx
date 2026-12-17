import { Loader2, RefreshCw, WifiOff } from 'lucide-react'
import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/apiClient'

export function WarmupBanner() {
  const [phase, setPhase] = useState('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true

    const slowTimer = window.setTimeout(() => {
      if (active) setPhase('waking')
    }, 1800)

    apiClient
      .get('/health')
      .then(() => {
        window.clearTimeout(slowTimer)
        if (active) setPhase('ready')
      })
      .catch(() => {
        window.clearTimeout(slowTimer)
        if (active) setPhase('offline')
      })

    return () => {
      active = false
      window.clearTimeout(slowTimer)
    }
  }, [attempt])

  if (phase === 'ready' || phase === 'checking') {
    return null
  }

  return (
    <div className="shrink-0 border-b border-amber-200 bg-amber-50 px-6 py-2 text-xs text-amber-900">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          {phase === 'waking' ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin text-warning" />
          ) : (
            <WifiOff className="h-3.5 w-3.5 text-danger" />
          )}
          <span>
            {phase === 'waking'
              ? 'Waking up FastAPI backend... First request after idle may take ~30–45s.'
              : 'Backend /api/v1/health is unreachable right now.'}
          </span>
        </div>

        <button
          type="button"
          onClick={() => {
            setPhase('checking')
            setAttempt((n) => n + 1)
          }}
          className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-xs font-semibold text-amber-900 hover:bg-amber-100"
        >
          <RefreshCw className="h-3 w-3" />
          <span>Retry</span>
        </button>
      </div>
    </div>
  )
}
