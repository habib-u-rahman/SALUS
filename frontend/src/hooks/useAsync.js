// Small data-loading hook: runs an async function, tracks loading/error,
// and exposes reload() (plus a quiet reload that keeps the old data on
// screen while fetching, used when live events arrive).
// Belongs to: shared infrastructure (frontend hooks).

import { useCallback, useEffect, useRef, useState } from 'react'
import { errorMessage } from '../services/authApi.js'

export default function useAsync(fn, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const latest = useRef(0)

  const run = useCallback(
    async (quiet = false) => {
      const id = ++latest.current
      if (!quiet) setLoading(true)
      try {
        const result = await fn()
        if (id === latest.current) {
          setData(result)
          setError('')
        }
      } catch (err) {
        if (id === latest.current) setError(errorMessage(err))
      } finally {
        if (id === latest.current) setLoading(false)
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    deps,
  )

  useEffect(() => {
    run()
  }, [run])

  const reload = useCallback(() => run(false), [run])
  const refresh = useCallback(() => run(true), [run])
  return { data, setData, error, loading, reload, refresh }
}

// Debounce a callback so a burst of live events triggers one refresh.
export function useDebounced(fn, ms = 400) {
  const timer = useRef(null)
  const saved = useRef(fn)
  useEffect(() => {
    saved.current = fn
  }, [fn])
  useEffect(() => () => clearTimeout(timer.current), [])
  return useCallback(() => {
    clearTimeout(timer.current)
    timer.current = setTimeout(() => saved.current(), ms)
  }, [ms])
}
