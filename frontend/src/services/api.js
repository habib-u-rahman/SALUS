// Axios instance for talking to the FastAPI backend.
// Belongs to: shared infrastructure (frontend services), used by every page.

import axios from 'axios'
import { loadSession } from './tokenStore.js'

export const API_ROOT = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const api = axios.create({
  baseURL: `${API_ROOT}/api/v1`,
})

// Attach the access token to every request.
api.interceptors.request.use((config) => {
  const session = loadSession()
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`
  }
  return config
})

// TODO: response interceptor to refresh the access token on 401 and retry.

export default api
