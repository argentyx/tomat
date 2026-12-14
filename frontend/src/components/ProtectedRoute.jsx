import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import BootScreen from './BootScreen.jsx'

export function ProtectedRoute() {
  const { status, isAuthenticated, bootError, retry, logout } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <BootScreen />
  if (status === 'error') {
    return (
      <BootScreen
        error={bootError}
        onRetry={retry}
        onLogout={logout}
      />
    )
  }
  if (!isAuthenticated) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    )
  }
  return <Outlet />
}

export function PublicOnly({ children }) {
  const { status, isAuthenticated } = useAuth()
  if (status === 'loading') return <BootScreen />
  if (isAuthenticated) return <Navigate to="/" replace />
  return children
}
