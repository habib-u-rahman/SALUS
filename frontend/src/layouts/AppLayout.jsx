// Shared layout for signed-in screens (patient/nurse/doctor/admin): a
// sidebar with the role's navigation and live-connection status, the
// content area, and the stack of live alert notifications.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side), reused by
// every role's pages.

import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useLive } from '../context/LiveContext.jsx'
import { ROLE_LABEL, pct } from '../utils/format.js'

const NAV = {
  doctor: [
    { to: '/doctor/dashboard', label: 'Ward overview', icon: 'grid' },
    { to: '/doctor/alerts', label: 'Alerts', icon: 'bell' },
    { to: '/doctor/demo-generator', label: 'Demo generator', icon: 'pulse' },
  ],
  nurse: [
    { to: '/nurse/station', label: 'My patients', icon: 'bed' },
    { to: '/nurse/alerts', label: 'Bedside alerts', icon: 'bell' },
  ],
  admin: [
    { to: '/admin/overview', label: 'Overview', icon: 'grid' },
    { to: '/admin/account-requests', label: 'Account requests', icon: 'user-check' },
    { to: '/admin/users', label: 'Users', icon: 'users' },
    { to: '/admin/demo-generator', label: 'Demo generator', icon: 'pulse' },
    { to: '/admin/settings', label: 'Alert settings', icon: 'sliders' },
    { to: '/admin/audit-log', label: 'Audit log', icon: 'list' },
  ],
  patient: [{ to: '/patient/home', label: 'My health', icon: 'heart' }],
}

const ICONS = {
  grid: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  bell: 'M18 16v-5a6 6 0 0 0-12 0v5l-2 2h16zM10 20a2 2 0 0 0 4 0',
  bed: 'M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5M7 11.5a1.5 1.5 0 1 0 0-.01',
  'user-check': 'M15 19a6 6 0 0 0-12 0M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM16 11l2 2 4-4',
  users: 'M17 20a5 5 0 0 0-10 0M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM21 20a4 4 0 0 0-3-3.9M3 20a4 4 0 0 1 3-3.9',
  pulse: 'M3 12h4l3-8 4 16 3-8h4',
  sliders: 'M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6',
  list: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  heart: 'M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21.2l8.8-8.8a5.5 5.5 0 0 0 0-7.8z',
}

function Icon({ name, className = 'size-5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  )
}

function LiveDot() {
  const { status } = useLive()
  const style = {
    live: ['bg-emerald-500', 'Live updates on'],
    connecting: ['bg-amber-400', 'Connecting…'],
    offline: ['bg-slate-400', 'Reconnecting…'],
  }[status]
  return (
    <span className="flex items-center gap-2 text-xs text-slate-300">
      <span className={`size-2 rounded-full ${style[0]} ${status === 'live' ? 'animate-pulse' : ''}`} />
      {style[1]}
    </span>
  )
}

function Toasts() {
  const { toasts, dismiss } = useLive()
  const { user } = useAuth()
  if (!['doctor', 'nurse'].includes(user?.role)) return null
  // Nurses escalate alerts themselves; only doctors need the escalation pop-up.
  const shown = toasts.filter((t) => t.type === 'alert.raised' || user.role === 'doctor')
  if (!shown.length) return null
  return (
    <div className="fixed right-4 bottom-4 z-50 flex w-[360px] max-w-[calc(100vw-2rem)] flex-col gap-3">
      {shown.map(({ id, type, alert }) => (
        <div key={id} role="alert" className={`rounded-2xl border bg-white p-4 shadow-xl ${alert.severity === 'critical' ? 'border-red-300' : 'border-orange-300'}`}>
          <div className="flex items-start gap-3">
            <span className={`mt-1 size-2.5 shrink-0 rounded-full ${alert.severity === 'critical' ? 'bg-red-600' : 'bg-orange-500'} animate-pulse`} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted">
                {type === 'alert.escalated' ? 'Escalated to doctor' : 'New sepsis alert'}
              </p>
              <p className="mt-0.5 font-semibold text-ink">
                {alert.patient.full_name} · bed {alert.patient.bed ?? '—'}
              </p>
              <p className="text-sm text-muted">Risk {pct(alert.risk_score)}</p>
              <Link
                to={`/${user.role}/alerts/${alert.id}`}
                onClick={() => dismiss(id)}
                className="mt-2 inline-block text-sm font-semibold text-brand-700 hover:underline"
              >
                Open alert →
              </Link>
            </div>
            <button type="button" onClick={() => dismiss(id)} className="text-muted hover:text-ink" aria-label="Dismiss">
              ×
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}

export default function AppLayout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const links = NAV[user?.role] ?? []

  function onSignOut() {
    logout()
    navigate('/sign-in', { replace: true })
  }

  const sidebar = (
    <aside className="flex h-full w-64 shrink-0 flex-col bg-brand-900 px-4 py-5 text-white">
      <div className="flex items-center gap-2.5 px-2">
        <svg viewBox="0 0 24 28" className="size-7 text-white" fill="currentColor" aria-hidden="true">
          <path d="M12 0 1 4v9c0 7.2 4.6 12.6 11 15 6.4-2.4 11-7.8 11-15V4z" />
        </svg>
        <span className="font-display text-2xl font-bold tracking-tight">SALUS</span>
      </div>
      <div className="mt-2 px-2">
        <LiveDot />
      </div>

      <nav className="mt-8 flex flex-col gap-1">
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            onClick={() => setOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon name={l.icon} />
            {l.label}
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto rounded-xl bg-white/10 p-3 text-sm">
        <p className="truncate font-semibold">{user?.full_name}</p>
        <p className="text-slate-300">
          {ROLE_LABEL[user?.role]}
          {user?.ward ? ` · ${user.ward}` : ''}
        </p>
        <button
          type="button"
          onClick={onSignOut}
          className="mt-3 w-full rounded-lg border border-white/25 px-3 py-2 text-sm font-medium text-white hover:bg-white/10"
        >
          Sign out
        </button>
      </div>
    </aside>
  )

  return (
    <div className="flex min-h-screen bg-[#f4f6fb]">
      <div className="sticky top-0 hidden h-screen lg:block">{sidebar}</div>
      {open && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          {sidebar}
          <button type="button" aria-label="Close menu" className="flex-1 bg-black/40" onClick={() => setOpen(false)} />
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center gap-3 border-b border-line bg-white px-4 py-3 lg:hidden">
          <button type="button" onClick={() => setOpen(true)} className="rounded-lg border border-line px-3 py-1.5 text-sm">
            Menu
          </button>
          <span className="font-display text-lg font-bold text-brand-800">SALUS</span>
        </div>
        <main className="mx-auto w-full max-w-[1400px] flex-1 p-4 sm:p-6 xl:p-8">{children}</main>
      </div>
      <Toasts />
    </div>
  )
}
