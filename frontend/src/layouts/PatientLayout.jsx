// Patient portal shell with sidebar, top bar and footer. Belongs to: Module 7 Patient Portal.

import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { t } from '../i18n/index.js'

const navItems = [
  { to: '/patient/home', label: 'nav.home', icon: 'home' },
  { to: '/patient/medicines', label: 'nav.medicines', icon: 'pill' },
  { to: '/patient/add-medicine', label: 'nav.addMedicine', icon: 'plus' },
  { to: '/patient/reminders', label: 'nav.reminders', icon: 'bell' },
  { to: '/patient/ask', label: 'nav.ask', icon: 'chat' },
  { to: '/patient/family', label: 'nav.family', icon: 'users' },
  { to: '/patient/my-record', label: 'nav.hospitalRecord', icon: 'heart' },
]

function ShieldLogo() {
  return (
    <span className="relative block size-9 shrink-0 text-white" aria-hidden="true">
      <svg viewBox="0 0 24 28" className="size-full" fill="currentColor">
        <path d="M12 0 1 4v9c0 7.2 4.6 12.6 11 15 6.4-2.4 11-7.8 11-15V4z" />
      </svg>
      <svg viewBox="0 0 18 10" className="absolute left-1/2 top-1/2 size-[18px] -translate-x-1/2 -translate-y-1/2" fill="none" stroke="var(--color-brand-800)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M1 5h3l1.6-3 2.8 6L10.2 5H17" />
      </svg>
    </span>
  )
}

function NavIcon({ name }) {
  if (name === 'plus') {
    return (
      <svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <circle cx="12" cy="12" r="9" />
        <path d="M12 8v8M8 12h8" />
      </svg>
    )
  }
  if (name === 'chat') {
    return (
      <svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M21 11.5a8 8 0 01-8.5 8H8l-5 2 1.7-5A8.5 8.5 0 113 11.5a8.5 8.5 0 018-8.5h2a8 8 0 018 8.5z" />
      </svg>
    )
  }

  const paths = {
    home: 'M3 11l9-7 9 7v9a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1v-9z',
    pill: 'M10.5 13.5l3-3m-8 7a4.24 4.24 0 006 0l6-6a4.24 4.24 0 000-6 4.24 4.24 0 00-6 0l-6 6a4.24 4.24 0 000 6z',
    bell: 'M18 8a6 6 0 00-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9zm-8 12h4',
    users: 'M16 21v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2M9 11a4 4 0 100-8 4 4 0 000 8zm13 10v-2a4 4 0 00-3-3.87m-2-12a4 4 0 010 7.75',
    heart: 'M20.8 4.6a5.5 5.5 0 00-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 00-7.8 7.8L12 21.2l8.8-8.8a5.5 5.5 0 000-7.8z',
  }
  return (
    <svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={paths[name]} />
    </svg>
  )
}

export default function PatientLayout({ children, title = 'Home' }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const name = user?.full_name || 'Ayesha Khalid'
  const initials = name.split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase()

  function onSignOut() {
    logout()
    navigate('/sign-in', { replace: true })
  }

  return (
    <div className="min-h-screen bg-patient-surface text-ink">
      <aside className="fixed inset-y-0 left-0 z-30 flex w-[220px] flex-col bg-gradient-to-b from-brand-800 to-patient-sidebar px-4 py-6 text-white xl:w-[280px]">
        <div className="flex items-center gap-3 px-2">
          <ShieldLogo />
          <span className="font-display text-2xl font-bold">SALUS</span>
        </div>
        <nav className="mt-8 space-y-1" aria-label="Patient navigation">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `flex h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium outline-none transition focus-visible:ring-2 focus-visible:ring-white/35 ${isActive ? 'bg-brand-600' : 'text-white/80 hover:bg-white/10'}`}
            >
              <NavIcon name={item.icon} />
              <span>{t(item.label)}</span>
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto space-y-1 border-t border-white/10 pt-4">
          <button type="button" className="flex h-11 w-full items-center gap-3 rounded-lg px-3 text-left text-sm text-white/60 opacity-70" disabled>
            <svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <path d="M4 7h6m4 0h6M4 17h10m4 0h2" />
              <circle cx="12" cy="7" r="2" />
              <circle cx="16" cy="17" r="2" />
            </svg>
            {t('nav.settings')}
          </button>
          <button type="button" onClick={onSignOut} className="flex h-11 w-full items-center gap-3 rounded-lg px-3 text-left text-sm text-white/80 hover:bg-white/10">
            <span aria-hidden="true">↪</span>{t('nav.signOut')}
          </button>
        </div>
      </aside>

      <div className="ml-[220px] flex min-h-screen flex-col xl:ml-[280px]">
        <header key={`${pathname}-header`} className="animate-auth-header flex h-[72px] shrink-0 items-center justify-between bg-white px-8">
          <h1 className="font-display text-xl font-semibold">{title}</h1>
          <div className="flex items-center gap-4">
            <button type="button" className="h-10 rounded-full border border-line bg-white px-4 text-sm text-ink shadow-sm" aria-label="Switch language">
              English <span className="mx-1 text-muted">|</span> اردو
            </button>
            <div className="flex items-center gap-2">
              <span className="grid size-9 place-items-center rounded-full bg-brand-700 text-sm font-semibold text-white" aria-label={`${name} avatar`}>{initials}</span>
              <span className="text-sm font-medium">{name}</span>
            </div>
          </div>
        </header>
        <main className="flex flex-1 flex-col px-8 py-7">
          <div key={`${pathname}-content`} className="animate-auth-card flex-1">{children}</div>
          <footer className="py-5 text-xs text-muted">{t('footer.medical')}</footer>
        </main>
      </div>
    </div>
  )
}
