// Axios instance for talking to the FastAPI backend.
// Belongs to: shared infrastructure (frontend services), used by every page.

import axios from 'axios'
import { clearSession, loadSession, updateSession } from './tokenStore.js'

export const API_ROOT = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const BASE_URL = `${API_ROOT}/api/v1`

const api = axios.create({ baseURL: BASE_URL })

// Attach the access token to every request.
api.interceptors.request.use((config) => {
  const session = loadSession()
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`
  }
  return config
})

// One refresh at a time: if several requests get a 401 together, they all
// wait for the same refresh instead of each starting their own.
let refreshing = null

async function refreshAccessToken(refreshToken) {
  // Plain axios (not `api`) so this call can never trigger the interceptor below.
  const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: refreshToken })
  updateSession({
    access_token: data.access_token,
    ...(data.refresh_token && { refresh_token: data.refresh_token }),
  })
  return data.access_token
}

// On a 401, refresh the access token once and retry the request. If the
// refresh fails too, the session is over: clear it and go to sign-in.
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const session = loadSession()
    const isAuthCall = original?.url?.startsWith('/auth/')

    if (error.response?.status !== 401 || !original || original._retried || isAuthCall || !session?.refresh_token) {
      return Promise.reject(error)
    }
    original._retried = true

    try {
      refreshing ??= refreshAccessToken(session.refresh_token).finally(() => {
        refreshing = null
      })
      const accessToken = await refreshing
      original.headers.Authorization = `Bearer ${accessToken}`
      return api(original)
    } catch {
      clearSession()
      window.location.assign('/sign-in')
      return Promise.reject(error)
    }
  },
)

export default api
