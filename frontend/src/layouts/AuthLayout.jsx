// Shared layout for all auth screens: hospital photo background, SALUS brand
// block on the left, white card on the right (stacked on small screens).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
//
// The photo is public/auth-bg.jpg; if it is missing, the blue gradient shows.
// Sign-in uses the bright photo as designed; the other screens add a blue overlay.

import { useLocation } from 'react-router-dom'

function ShieldIcon() {
  return (
    <svg viewBox="0 0 24 28" className="size-9 shrink-0 xl:size-11" fill="currentColor" aria-hidden="true">
      <path d="M12 0 1 4v9c0 7.2 4.6 12.6 11 15 6.4-2.4 11-7.8 11-15V4z" />
    </svg>
  )
}

export default function AuthLayout({ children }) {
  const { pathname } = useLocation()
  const overlay = pathname !== '/sign-in'

  return (
    <div className="relative min-h-screen overflow-hidden bg-gradient-to-br from-brand-800 to-brand-600">
    <div className="absolute inset-0 bg-[url('/auth-bg.png')] bg-cover bg-center" />
      {overlay && <div className="absolute inset-0 bg-brand-800/70" />}

      <div className="relative mx-auto flex min-h-screen max-w-[1920px] flex-col justify-center gap-8 px-4 py-8 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:gap-12 xl:px-[7.3vw]">
        <header className="text-white lg:max-w-[45%]">
          <div className="flex items-center gap-3">
            <ShieldIcon />
            <span className="font-display text-4xl font-bold tracking-tight xl:text-7xl">SALUS</span>
          </div>
          <p className="mt-3 max-w-xl font-display text-lg font-light leading-snug sm:text-xl xl:mt-6 xl:text-[32px]">
            Early sepsis warning and continuous medicine safety for hospitals
          </p>
        </header>

        <main className="w-full rounded-3xl bg-white p-6 shadow-2xl sm:p-10 lg:max-w-[620px] xl:p-12">
          {children}
        </main>
      </div>
    </div>
  )
}
