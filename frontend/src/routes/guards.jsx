// Route guards: keep logged-out people out of the role areas, keep each role
// in its own area, and keep logged-in people off the sign-in/register pages.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { Navigate, useLocation } from 'react-router-dom'
import { ROLE_HOME, destinationFor, useAuth } from '../context/AuthContext.jsx'

// Wrap a page that only `role` may open (e.g. role="doctor").
export function RequireRole({ role, children }) {
  const { user } = useAuth()
  const location = useLocation()

  // Not signed in: go to sign-in, and remember where they wanted to go.
  if (!user) {
    return <Navigate to="/sign-in" replace state={{ from: location }} />
  }
  // Signed in but the account is not usable yet (unverified / awaiting approval / suspended).
  if (user.status !== 'active') {
    return <Navigate to={destinationFor(user)} replace state={{ email: user.email, role: user.role }} />
  }
  // Active, but this is another role's area: send them to their own home.
  if (user.role !== role) {
    return <Navigate to={ROLE_HOME[user.role] ?? '/'} replace />
  }
  return children
}

// Wrap pages that make no sense once signed in (sign-in, register, forgot password).
export function PublicOnly({ children }) {
  const { user } = useAuth()
  if (user?.status === 'active') {
    return <Navigate to={ROLE_HOME[user.role] ?? '/'} replace />
  }
  return children
}
