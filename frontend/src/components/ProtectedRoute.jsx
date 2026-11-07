import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function ProtectedRoute({ role, perm }) {
  const { user, can } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role || (perm && !can(perm))) return <Navigate to="/" replace />
  return <Outlet />
}