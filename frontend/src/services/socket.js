// Socket.IO client for live alert/reading push to the dashboards.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { io } from 'socket.io-client'

// TODO: the backend currently exposes a raw FastAPI WebSocket endpoint
// (/ws/dashboard), not a Socket.IO server. Either switch the backend to
// python-socketio, or replace this with a plain WebSocket client once the
// realtime transport is finalised.
export function createDashboardSocket() {
  const url = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
  return io(url, { autoConnect: false })
}
