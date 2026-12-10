// Shared layout for logged-in screens (patient/nurse/doctor/admin): a
// sidebar for navigation plus a content area.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side), reused by
// every role's pages.

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function AppLayout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function onSignOut() {
    logout()
    navigate('/sign-in', { replace: true })
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <aside className="flex w-56 shrink-0 flex-col border-r border-gray-200 bg-white p-4">
        {/* TODO: role-based nav links (patient/nurse/doctor/admin) */}
        <div className="font-semibold text-gray-800">SALUS</div>

        <div className="mt-auto border-t border-gray-200 pt-4 text-sm">
          <p className="truncate font-medium text-gray-800">{user?.full_name}</p>
          <p className="mb-3 capitalize text-gray-500">{user?.role}</p>
          <button
            type="button"
            onClick={onSignOut}
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-700 hover:bg-gray-100"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="flex-1 p-6">{children}</main>
    </div>
  )
}
