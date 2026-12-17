import { useSelector } from 'react-redux'
import { Navigate, Outlet } from 'react-router'

export function ProtectedRoute({ allowedRoles = null, children }) {
  const { user, accessToken } = useSelector((state) => state.auth)

  if (!accessToken) {
    return <Navigate to="/login" replace />
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />
  }

  return children || <Outlet />
}
