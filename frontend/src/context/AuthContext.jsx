// Holds the logged-in user, role, and access/refresh tokens; exposes
// login/logout to the rest of the app.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { createContext, useContext, useState } from 'react'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)

  // TODO: login(email, password) -> calls POST /auth/login, stores tokens.
  // TODO: logout() -> clears tokens, resets user to null.
  // TODO: load persisted token from storage on mount and fetch /users/me.

  const value = { user, setUser }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
