// Holds the one live WebSocket connection for the signed-in user and lets
// any screen subscribe to events (new readings, risk scores, alerts) with
// useLiveEvent(). Also keeps a short list of
// alert notifications for the toast stack.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { connectDashboard } from '../services/socket.js'

const LiveContext = createContext({ status: 'offline', subscribe: () => () => {}, toasts: [], dismiss: () => {} })

export function LiveProvider({ enabled, children }) {
  const [status, setStatus] = useState('offline')
  const [toasts, setToasts] = useState([])
  const listeners = useRef(new Set())

  const dismiss = useCallback((id) => setToasts((t) => t.filter((x) => x.id !== id)), [])

  useEffect(() => {
    if (!enabled) return undefined
    return connectDashboard({
      onStatus: setStatus,
      onEvent: (event) => {
        listeners.current.forEach((fn) => fn(event))
        if (event.type === 'alert.raised' || event.type === 'alert.escalated') {
          const alert = event.data
          setToasts((t) => [
            { id: `${alert.id}-${event.type}`, type: event.type, alert, at: Date.now() },
            ...t.filter((x) => x.id !== `${alert.id}-${event.type}`),
          ].slice(0, 4))
        }
      },
    })
  }, [enabled])

  const subscribe = useCallback((fn) => {
    listeners.current.add(fn)
    return () => listeners.current.delete(fn)
  }, [])

  return <LiveContext.Provider value={{ status, subscribe, toasts, dismiss }}>{children}</LiveContext.Provider>
}

export function useLive() {
  return useContext(LiveContext)
}

// Call `handler(event)` for every live event (optionally only some types).
export function useLiveEvent(handler, types) {
  const { subscribe } = useLive()
  const saved = useRef(handler)
  useEffect(() => {
    saved.current = handler
  }, [handler])
  const key = types?.join(',')
  useEffect(() => {
    const wanted = key ? new Set(key.split(',')) : null
    return subscribe((event) => {
      if (!wanted || wanted.has(event.type) || [...wanted].some((t) => t.endsWith('*') && event.type.startsWith(t.slice(0, -1)))) {
        saved.current(event)
      }
    })
  }, [subscribe, key])
}

