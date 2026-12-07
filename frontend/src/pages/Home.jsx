// Landing page: confirms the frontend can reach the backend by calling
// GET /health. Belongs to: shared infrastructure (not owned by one module).

import { useEffect, useState } from 'react'
import { API_ROOT } from '../services/api.js'

export default function Home() {
  const [status, setStatus] = useState('checking...')

  useEffect(() => {
    fetch(`${API_ROOT}/health`)
      .then((res) => res.json())
      .then((data) => setStatus(data.status))
      .catch(() => setStatus('unreachable'))
  }, [])

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-2">
      <h1 className="text-2xl font-semibold">SALUS</h1>
      <p>Backend: {status}</p>
    </div>
  )
}
