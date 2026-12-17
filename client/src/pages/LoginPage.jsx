import { AlertTriangle, BookOpenCheck, CheckCircle2, FileText, LogIn, Quote } from 'lucide-react'
import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, Navigate, useNavigate } from 'react-router'
import { Button } from '@/components/ui/Button'
import { clearAuthError, loginUser } from '@/store/slices/authSlice'

export default function LoginPage() {
  const dispatch = useDispatch()
  const navigate = useNavigate()
  const { user, accessToken, status, error } = useSelector((state) => state.auth)
  const [form, setForm] = useState({ email: '', password: '' })

  if (user && accessToken) {
    return <Navigate to="/dashboard" replace />
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const result = await dispatch(loginUser(form))
    if (loginUser.fulfilled.match(result)) {
      navigate('/dashboard', { replace: true })
    }
  }

  return (
    <div className="grid min-h-screen bg-canvas lg:grid-cols-12">
      <main className="flex items-center justify-center px-5 py-12 lg:col-span-5">
        <div className="w-full max-w-md space-y-6">
          <div>
            <div className="inline-flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent text-white shadow-xs">
                <BookOpenCheck className="h-5 w-5" />
              </div>
              <span className="font-serif text-xl font-bold text-ink">ResearchOS</span>
            </div>

            <h1 className="mt-5 font-serif text-3xl font-bold tracking-tight text-ink">
              Sign in to Evidence Studio
            </h1>
            <p className="mt-1.5 text-sm text-ink-muted">
              Enter your workspace credentials to search literature and verify citations.
            </p>
          </div>

          {error ? (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-rose-700">
              {error}
            </div>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-4">
            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Work Email</span>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => {
                  if (error) dispatch(clearAuthError())
                  setForm((prev) => ({ ...prev, email: e.target.value }))
                }}
                placeholder="researcher@org.ai"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Password</span>
              <input
                type="password"
                required
                value={form.password}
                onChange={(e) => {
                  if (error) dispatch(clearAuthError())
                  setForm((prev) => ({ ...prev, password: e.target.value }))
                }}
                placeholder="••••••••"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <Button type="submit" size="lg" disabled={status === 'loading'} className="w-full">
              <LogIn className="h-4 w-4" />
              <span>{status === 'loading' ? 'Signing in...' : 'Open Workbench'}</span>
            </Button>
          </form>

          <p className="border-t border-line pt-5 text-sm text-ink-muted">
            New organization?{' '}
            <Link to="/register" className="font-semibold text-accent hover:underline">
              Create research workspace
            </Link>
          </p>
        </div>
      </main>

      <aside className="relative hidden flex-col justify-center overflow-hidden bg-[#1a1333] p-10 text-white lg:col-span-7 lg:flex">
        <div className="pointer-events-none absolute -right-20 -top-20 h-80 w-80 rounded-full bg-violet-500/25 blur-3xl" />

        <div className="relative mx-auto w-full max-w-xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full border border-violet-400/30 bg-violet-500/15 px-3 py-1 font-mono text-xs text-violet-200">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
            <span>Citation Guard · 100% Quote Verified</span>
          </div>

          <div className="rounded-2xl border border-white/15 bg-white/5 p-6 backdrop-blur-sm">
            <div className="flex items-center justify-between text-xs text-violet-200">
              <span className="font-mono uppercase tracking-wider">Sample Evidence Dossier</span>
              <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 font-mono text-emerald-300">
                Precision 1.00
              </span>
            </div>

            <h2 className="mt-3 font-serif text-2xl font-bold text-white">
              Cross-Source MMR Retrieval &amp; Conflict Synthesis
            </h2>

            <p className="mt-2.5 text-sm leading-relaxed text-slate-300">
              Maximal Marginal Relevance with per-source caps improves multi-hop recall across
              heterogeneous corpora, while deterministic quote checks strip ungrounded claims.
            </p>

            <div className="mt-4 flex flex-wrap gap-2">
              <span className="inline-flex items-center gap-1 rounded-full border border-violet-400/30 bg-violet-500/20 px-2.5 py-1 font-mono text-xs text-violet-200">
                <FileText className="h-3 w-3" />
                ACL 2026 · Page 4
              </span>
              <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/30 bg-amber-500/15 px-2.5 py-1 font-mono text-xs text-amber-200">
                <AlertTriangle className="h-3 w-3" />
                1 Precision Tradeoff Flagged
              </span>
            </div>

            <blockquote className="mt-4 border-l-2 border-violet-400 pl-3 font-serif text-sm italic text-violet-100">
              <Quote className="mb-1 inline h-3.5 w-3.5 text-violet-300" /> &ldquo;Validating
              assertions against exact source_id and chunk_id spans catches 100% of fabricated
              citation indices.&rdquo;
            </blockquote>
          </div>
        </div>
      </aside>
    </div>
  )
}
