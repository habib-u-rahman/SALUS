// Holds the logged-in user and tokens; exposes login/logout to the app.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { createContext, useContext, useEffect, useState } from 'react'
import * as authApi from '../services/authApi.js'
import { clearSession, loadSession, saveSession, updateSession } from '../services/tokenStore.js'

const AuthContext = createContext(null)

// Where each role lands after signing in.
export const ROLE_HOME = {
  patient: '/patient/home',
  nurse: '/nurse/station',
  doctor: '/doctor/dashboard',
  admin: '/admin/overview',
}

// Where a user should go right after authenticating, based on account status.
export function destinationFor(user) {
  if (user.status === 'pending_verification') return '/verify-email'
  if (user.status === 'pending_approval') return '/under-review'
  return ROLE_HOME[user.role] ?? '/'
}

export function AuthProvider({ children }) {
  // Restore a saved session (if any) on first render.
  const [user, setUser] = useState(() => loadSession()?.user ?? null)

  async function login(email, password, remember = false) {
    const data = await authApi.login({ email, password, rememberMe: remember })
    saveSession(data, remember)
    setUser(data.user)
    return data.user
  }

  // Store a session issued outside the login form (e.g. auto-sign-in right
  // after email verification), then return where that user should land.
  function completeSession(data, remember = false) {
    saveSession(data, remember)
    setUser(data.user)
    return destinationFor(data.user)
  }

  function logout() {
    const session = loadSession()
    clearSession()
    setUser(null)
    // Revoke the refresh token on the server, but never block or fail the sign-out.
    if (session?.refresh_token) authApi.logout(session).catch(() => {})
  }

  // On start, refresh the saved user from the server: an admin may have
  // changed their role, ward or status since they last signed in.
  useEffect(() => {
    if (!loadSession()?.access_token) return
    authApi
      .me()
      .then((fresh) => {
        const next = { id: fresh.id, full_name: fresh.full_name, email: fresh.email, role: fresh.role,
          status: fresh.status, ward: fresh.ward }
        updateSession({ user: next })
        setUser(next)
      })
      .catch(() => {
        /* offline or session over: api.js already handles a dead session */
      })
  }, [])

  const value = { user, setUser, login, logout, completeSession }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
