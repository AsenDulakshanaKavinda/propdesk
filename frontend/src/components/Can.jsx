import { useAuth } from '../context/AuthContext.jsx'

export default function Can({ perm, children, fallback = null }) {
  const { can } = useAuth()
  return can(perm) ? children : fallback
}