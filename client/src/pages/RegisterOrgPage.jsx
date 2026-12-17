import { BookOpenCheck, CheckCircle2, Layers, ShieldCheck, UserPlus } from 'lucide-react'
import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, Navigate, useNavigate } from 'react-router'
import { Button } from '@/components/ui/Button'
import { clearAuthError, registerOrg } from '@/store/slices/authSlice'

export default function RegisterOrgPage() {
  const dispatch = useDispatch()
  const navigate = useNavigate()
  const { user, accessToken, status, error } = useSelector((state) => state.auth)
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    organization_name: '',
  })

  if (user && accessToken) {
    return <Navigate to="/dashboard" replace />
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const result = await dispatch(registerOrg(form))
    if (registerOrg.fulfilled.match(result)) {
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
              Create Organization
            </h1>
            <p className="mt-1.5 text-sm text-ink-muted">
              Provision your isolated tenant and starter RAG evaluation workspace.
            </p>
          </div>

          {error ? (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-rose-700">
              {error}
            </div>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-4">
            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Full Name</span>
              <input
                type="text"
                required
                minLength={2}
                value={form.name}
                onChange={(e) => {
                  if (error) dispatch(clearAuthError())
                  setForm((prev) => ({ ...prev, name: e.target.value }))
                }}
                placeholder="Siva Kumar"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Organization Name</span>
              <input
                type="text"
                required
                minLength={2}
                value={form.organization_name}
                onChange={(e) => {
                  if (error) dispatch(clearAuthError())
                  setForm((prev) => ({ ...prev, organization_name: e.target.value }))
                }}
                placeholder="Northstar Research Labs"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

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
                placeholder="siva@northstar.ai"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <label className="block space-y-1.5 text-sm font-semibold text-ink">
              <span>Password (min 8 chars)</span>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => {
                  if (error) dispatch(clearAuthError())
                  setForm((prev) => ({ ...prev, password: e.target.value }))
                }}
                placeholder="••••••••"
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm font-normal focus:border-accent focus:outline-none focus:ring-2 focus:ring-violet-500/15"
              />
            </label>

            <Button type="submit" size="lg" disabled={status === 'loading'} className="w-full">
              <UserPlus className="h-4 w-4" />
              <span>{status === 'loading' ? 'Creating workspace...' : 'Register Organization'}</span>
            </Button>
          </form>

          <p className="border-t border-line pt-5 text-sm text-ink-muted">
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-accent hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </main>

      <aside className="relative hidden flex-col justify-center overflow-hidden bg-[#1a1333] p-10 text-white lg:col-span-7 lg:flex">
        <div className="pointer-events-none absolute -bottom-20 -right-20 h-80 w-80 rounded-full bg-violet-500/25 blur-3xl" />

        <div className="relative mx-auto w-full max-w-xl space-y-5">
          <h2 className="font-serif text-3xl font-bold leading-tight">
            Built for multi-source literature synthesis &amp; human verification.
          </h2>
          <div className="grid gap-3 pt-2">
            <div className="flex items-start gap-3 rounded-xl border border-white/10 bg-white/5 p-4">
              <Layers className="mt-0.5 h-5 w-5 shrink-0 text-violet-300" />
              <div>
                <p className="text-sm font-semibold">arXiv, Crossref, OpenAlex &amp; PDFs</p>
                <p className="text-xs text-slate-300">
                  Ingest papers with reliability tiers, freshness scoring, and SSRF protection.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3 rounded-xl border border-white/10 bg-white/5 p-4">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
              <div>
                <p className="text-sm font-semibold">6-Stage LangGraph + Contradiction Matrix</p>
                <p className="text-xs text-slate-300">
                  Decomposes subtopics, surfaces conflicting claims, and checks verbatim quotes.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3 rounded-xl border border-white/10 bg-white/5 p-4">
              <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-violet-300" />
              <div>
                <p className="text-sm font-semibold">Tenant-Isolated RBAC &amp; Audit Trail</p>
                <p className="text-xs text-slate-300">
                  Admin, researcher, and reviewer sign-offs with versioned Markdown/JSON exports.
                </p>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </div>
  )
}
