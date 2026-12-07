// Axios instance for talking to the FastAPI backend.
// Belongs to: shared infrastructure (frontend services), used by every page.

import axios from 'axios'

export const API_ROOT = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const api = axios.create({
  baseURL: `${API_ROOT}/api/v1`,
})

// TODO: request interceptor to attach the access token from AuthContext.
// TODO: response interceptor to refresh the access token on 401 and retry.

export default api
