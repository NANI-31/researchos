import {
  BookOpenCheck,
  Building2,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { NavLink, Outlet, useNavigate, useParams } from 'react-router'
import { WarmupBanner } from '@/components/common/WarmupBanner'
import { Tooltip } from '@/components/ui/Tooltip'
import { ROLES } from '@/config/constants'
import { cn } from '@/lib/cn'
import { logoutUser } from '@/store/slices/authSlice'
import { fetchWorkspaces } from '@/store/slices/workspacesSlice'

export function AppShell({ children }) {
  const dispatch = useDispatch()
  const navigate = useNavigate()
  const { workspaceId } = useParams()
  const { user, organization } = useSelector((state) => state.auth)
  const { items: workspaces } = useSelector((state) => state.workspaces)
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    if (workspaces.length === 0) {
      dispatch(fetchWorkspaces())
    }
  }, [dispatch, workspaces.length])

  const handleLogout = async () => {
    setMobileOpen(false)
    await dispatch(logoutUser())
    navigate('/login', { replace: true })
  }

  const canAudit = user?.role === ROLES.ADMIN || user?.role === ROLES.REVIEWER
  const navItems = [
    { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
    { to: '/workspaces', label: 'Workspaces', icon: FolderKanban },
    ...(canAudit ? [{ to: '/audit-logs', label: 'Audit Logs', icon: ShieldCheck }] : []),
  ]

  const initials = (user?.name || 'U')
    .split(' ')
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  const renderWorkspacePane = (onSelect) => (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-line px-4 py-3.5">
        <div className="min-w-0">
          <p className="font-serif text-base font-bold tracking-tight text-ink">ResearchOS</p>
          <p className="truncate text-[11px] font-medium text-ink-muted">
            {organization?.name || 'Evidence Studio'}
          </p>
        </div>
        <NavLink
          to="/workspaces"
          onClick={onSelect}
          title="Browse workspaces"
          className="flex h-7 w-7 items-center justify-center rounded-lg border border-line bg-surface text-ink-muted transition hover:border-violet-300 hover:text-accent"
        >
          <Plus className="h-3.5 w-3.5" />
        </NavLink>
      </div>

      <div className="custom-scrollbar flex-1 space-y-1.5 overflow-y-auto px-3 py-3">
        <p className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
          Workspaces ({workspaces.length})
        </p>
        {workspaces.map((ws) => {
          const active = workspaceId === ws.id
          return (
            <NavLink
              key={ws.id}
              to={`/workspaces/${ws.id}`}
              onClick={onSelect}
              className={cn(
                'block rounded-xl border px-3 py-2.5 transition',
                active
                  ? 'border-violet-300 bg-surface shadow-xs'
                  : 'border-transparent hover:border-line hover:bg-surface/70',
              )}
            >
              <p
                className={cn(
                  'truncate text-sm font-semibold',
                  active ? 'text-accent-strong' : 'text-ink',
                )}
              >
                {ws.title}
              </p>
              <div className="mt-1 flex items-center justify-between font-mono text-[11px] text-ink-muted">
                <span>{ws.source_count || 0} src</span>
                <span>{ws.open_contradiction_count || 0} conflicts</span>
              </div>
            </NavLink>
          )
        })}
      </div>

      {user ? (
        <div className="border-t border-line bg-surface/60 px-3.5 py-3">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-bold text-accent-strong">
              {initials}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-ink">{user.name}</p>
              <p className="text-[11px] uppercase tracking-wide text-ink-muted">{user.role}</p>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )

  return (
    <div className="flex h-screen overflow-hidden bg-canvas text-ink">
      {/* Slim Activity Icon Rail (Obsidian / Knowledge IDE style) */}
      <aside className="hidden w-16 shrink-0 flex-col items-center justify-between bg-[#1a1333] py-4 text-white lg:flex">
        <div className="flex flex-col items-center gap-5">
          <NavLink
            to="/dashboard"
            aria-label="ResearchOS Overview"
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent text-white shadow-sm"
          >
            <BookOpenCheck className="h-5 w-5" />
          </NavLink>

          <nav aria-label="Primary icon navigation" className="flex flex-col items-center gap-2">
            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <Tooltip key={item.to} content={item.label} side="right">
                  <span className="inline-flex">
                    <NavLink
                      to={item.to}
                      aria-label={item.label}
                      className={({ isActive }) =>
                        cn(
                          'flex h-10 w-10 items-center justify-center rounded-xl transition',
                          isActive
                            ? 'bg-violet-500/30 text-violet-200 ring-1 ring-violet-400/50'
                            : 'text-slate-400 hover:bg-white/10 hover:text-white',
                        )
                      }
                    >
                      <Icon className="h-5 w-5 shrink-0" />
                    </NavLink>
                  </span>
                </Tooltip>
              )
            })}
          </nav>
        </div>

        <div className="flex flex-col items-center gap-2">
          {organization ? (
            <Tooltip content={organization.name} side="right">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/10 text-violet-300">
                <Building2 className="h-4 w-4" />
              </div>
            </Tooltip>
          ) : null}

          <Tooltip content="Sign out" side="right">
            <button
              type="button"
              onClick={handleLogout}
              aria-label="Sign out"
              className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl text-slate-400 transition hover:bg-rose-500/20 hover:text-rose-200"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </Tooltip>
        </div>
      </aside>

      {/* Secondary Contextual Workspace Switcher Panel */}
      <aside className="hidden w-60 shrink-0 border-r border-line bg-elevated/75 lg:block">
        {renderWorkspacePane()}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <button
            type="button"
            aria-label="Close navigation overlay"
            onClick={() => setMobileOpen(false)}
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
          />
          <aside className="relative z-10 flex w-72 flex-col bg-elevated shadow-2xl">
            <div className="flex items-center justify-between border-b border-line bg-[#1a1333] px-4 py-3 text-white">
              <div className="flex items-center gap-2">
                <BookOpenCheck className="h-4 w-4 text-violet-300" />
                <span className="font-serif text-base font-bold">ResearchOS</span>
              </div>
              <button
                type="button"
                aria-label="Close navigation"
                onClick={() => setMobileOpen(false)}
                className="cursor-pointer rounded-lg p-1 text-slate-300 hover:bg-white/10"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex gap-1 border-b border-line bg-surface p-2">
              {navItems.map((item) => {
                const Icon = item.icon
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        'flex flex-1 items-center justify-center gap-1 rounded-lg px-2 py-1.5 text-xs font-semibold',
                        isActive ? 'bg-accent-soft text-accent-strong' : 'text-ink-muted',
                      )
                    }
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span>{item.label}</span>
                  </NavLink>
                )
              })}
            </div>
            <div className="min-h-0 flex-1">{renderWorkspacePane(() => setMobileOpen(false))}</div>
            <div className="border-t border-line bg-surface p-3">
              <button
                type="button"
                onClick={handleLogout}
                className="flex w-full cursor-pointer items-center justify-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 py-2 text-xs font-semibold text-danger"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Sign out</span>
              </button>
            </div>
          </aside>
        </div>
      ) : null}

      {/* Main Scrollable Research Workbench */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <WarmupBanner />
        <div className="custom-scrollbar stable-scrollbar flex-1 overflow-y-auto overflow-x-hidden">
          <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-8">
            {children || <Outlet />}
          </main>
        </div>
      </div>

      <button
        type="button"
        onClick={() => setMobileOpen(true)}
        aria-label="Open workspace navigation"
        className="fixed bottom-5 right-5 z-40 flex h-11 w-11 cursor-pointer items-center justify-center rounded-full bg-[#1a1333] text-white shadow-lg ring-2 ring-violet-300/30 transition hover:bg-accent lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>
    </div>
  )
}
