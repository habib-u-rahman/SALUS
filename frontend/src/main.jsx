// Frontend entry point: mounts the React app.
// Belongs to: shared infrastructure (frontend composition root).

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import { AuthProvider, useAuth } from './context/AuthContext.jsx'
import { LiveProvider } from './context/LiveContext.jsx'
import './index.css'

// One live connection for the whole signed-in session (not one per page).
function LiveRoot() {
  const { user } = useAuth()
  return (
    <LiveProvider key={user?.id ?? 'anonymous'} enabled={user?.status === 'active'}>
      <App />
    </LiveProvider>
  )
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <LiveRoot />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
