import { Suspense, lazy, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Navigate, Route, Routes } from 'react-router'
import { AppShell } from '@/components/layout/AppShell'
import { ProtectedRoute } from '@/components/layout/ProtectedRoute'
import { ROLES } from '@/config/constants'
import { registerUnauthorizedHandler } from '@/lib/apiClient'
import { fetchCurrentSession, forceLogout } from '@/store/slices/authSlice'

const LoginPage = lazy(() => import('@/pages/LoginPage'))
const RegisterOrgPage = lazy(() => import('@/pages/RegisterOrgPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const WorkspacesPage = lazy(() => import('@/pages/WorkspacesPage'))
const WorkspaceDetailPage = lazy(() => import('@/pages/WorkspaceDetailPage'))
const ResearchRunPage = lazy(() => import('@/pages/ResearchRunPage'))
const ReportDetailPage = lazy(() => import('@/pages/ReportDetailPage'))
const AuditLogsPage = lazy(() => import('@/pages/AuditLogsPage'))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage'))

function PageLoader() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center text-sm text-ink-muted">
      Loading studio view...
    </div>
  )
}

export default function App() {
  const dispatch = useDispatch()
  const { accessToken } = useSelector((state) => state.auth)

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      dispatch(forceLogout())
    })
  }, [dispatch])

  useEffect(() => {
    if (accessToken) {
      dispatch(fetchCurrentSession())
    }
  }, [accessToken, dispatch])

  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterOrgPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/workspaces" element={<WorkspacesPage />} />
            <Route path="/workspaces/:workspaceId" element={<WorkspaceDetailPage />} />
            <Route path="/runs/:runId" element={<ResearchRunPage />} />
            <Route path="/reports/:reportId" element={<ReportDetailPage />} />

            <Route element={<ProtectedRoute allowedRoles={[ROLES.ADMIN, ROLES.REVIEWER]} />}>
              <Route path="/audit-logs" element={<AuditLogsPage />} />
            </Route>

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>

        <Route path="/" element={<Navigate to={accessToken ? '/dashboard' : '/login'} replace />} />
      </Routes>
    </Suspense>
  )
}
