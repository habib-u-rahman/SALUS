// Stores the session (tokens + user) in localStorage ("Remember me") or
// sessionStorage (cleared when the browser closes). Every access is wrapped
// in try/catch because storage can be blocked by the browser.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

const KEY = 'salus.session'

function read(storage) {
  try {
    const raw = storage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function loadSession() {
  return read(localStorage) ?? read(sessionStorage)
}

export function saveSession(session, remember) {
  clearSession()
  try {
    ;(remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(session))
  } catch {
    /* storage unavailable: the session just lives in memory */
  }
}

export function clearSession() {
  try {
    localStorage.removeItem(KEY)
    sessionStorage.removeItem(KEY)
  } catch {
    /* ignore */
  }
}

// Merge new values (e.g. a refreshed access token) into the saved session,
// in whichever storage currently holds it, so "remember me" is respected.
export function updateSession(patch) {
  for (const storage of [localStorage, sessionStorage]) {
    const current = read(storage)
    if (current) {
      try {
        storage.setItem(KEY, JSON.stringify({ ...current, ...patch }))
      } catch {
        /* ignore */
      }
      return
    }
  }
}
