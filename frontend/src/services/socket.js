// Live dashboard channel: a plain WebSocket to the backend's /ws/dashboard,
// authenticated with the current access token. Reconnects automatically
// with back-off, refreshes the token if the server rejects it, and keeps
// the connection alive with a ping every 25 seconds.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import axios from 'axios'
import { API_ROOT } from './api.js'
import { loadSession, updateSession } from './tokenStore.js'

const WS_ROOT = API_ROOT.replace(/^http/, 'ws')
const POLICY_VIOLATION = 1008

async function refreshToken() {
  const session = loadSession()
  if (!session?.refresh_token) return null
  try {
    const { data } = await axios.post(`${API_ROOT}/api/v1/auth/refresh`, { refresh_token: session.refresh_token })
    updateSession({
      access_token: data.access_token,
      ...(data.refresh_token && { refresh_token: data.refresh_token }),
    })
    return data.access_token
  } catch {
    return null
  }
}

// onEvent(event) receives {type, patient_id, data}; onStatus(status) gets
// 'connecting' | 'live' | 'offline'. Returns a function that closes it.
export function connectDashboard({ onEvent, onStatus }) {
  let socket = null
  let closed = false
  let attempt = 0
  let pingTimer = null
  let retryTimer = null

  function open() {
    const token = loadSession()?.access_token
    if (!token || closed) return
    onStatus?.('connecting')
    socket = new WebSocket(`${WS_ROOT}/ws/dashboard?token=${encodeURIComponent(token)}`)

    socket.onopen = () => {
      attempt = 0
      onStatus?.('live')
      pingTimer = setInterval(() => socket?.readyState === 1 && socket.send('ping'), 25000)
    }
    socket.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data)
        if (event.type !== 'pong') onEvent?.(event)
      } catch {
        /* ignore malformed frames */
      }
    }
    socket.onclose = async (e) => {
      clearInterval(pingTimer)
      if (closed) return
      onStatus?.('offline')
      if (e.code === POLICY_VIOLATION) await refreshToken()
      attempt += 1
      const delay = Math.min(30000, 1000 * 2 ** Math.min(attempt, 5))
      retryTimer = setTimeout(open, delay)
    }
  }

  open()
  return () => {
    closed = true
    clearInterval(pingTimer)
    clearTimeout(retryTimer)
    socket?.close()
  }
}
