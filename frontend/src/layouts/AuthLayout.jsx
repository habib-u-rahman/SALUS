// Shared layout for all auth screens: hospital photo background, SALUS brand
// block on the left, white card on the right (stacked on small screens).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
//
// The photo is public/auth-bg.png; if it is missing, the blue gradient shows.
// Every screen gets the same treatment (photo + gradient + blobs) so sign-in
// and register don't look like two different products.

import { useLocation } from 'react-router-dom'

function ShieldIcon() {
  return (
    <svg viewBox="0 0 24 28" className="size-8 shrink-0 xl:size-10" fill="currentColor" aria-hidden="true">
      <path d="M12 0 1 4v9c0 7.2 4.6 12.6 11 15 6.4-2.4 11-7.8 11-15V4z" />
    </svg>
  )
}

export default function AuthLayout({ children }) {
  const { pathname } = useLocation()

  return (
    <div className="relative min-h-screen bg-gradient-to-br from-brand-800 to-brand-600">
      {/* Background photo, overlay and decorative blobs - clipped to its own
          layer so their motion/offsets can never cause page scroll. */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="animate-auth-bg absolute inset-0 bg-[url('/auth-bg.png')] bg-cover bg-center" />
        <div className="absolute inset-0 bg-gradient-to-br from-brand-900/75 via-brand-800/55 to-brand-600/40" />
        <div className="animate-auth-blob-a absolute -top-24 -left-24 size-[22rem] rounded-full bg-brand-400/25 blur-3xl" />
        <div className="animate-auth-blob-b absolute -right-16 -bottom-32 size-[26rem] rounded-full bg-brand-300/20 blur-3xl" />
      </div>

      <div className="relative mx-auto flex min-h-screen max-w-[1920px] flex-col justify-center gap-6 px-4 py-6 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:gap-10 xl:px-[7.3vw]">
        <header key={pathname} className="animate-auth-header text-white lg:max-w-[42%]">
          <div className="flex items-center gap-3">
            <ShieldIcon />
            <span className="font-display text-3xl font-bold tracking-tight xl:text-5xl">SALUS</span>
          </div>
          <p className="mt-3 max-w-xl font-display text-base font-light leading-snug sm:text-lg xl:mt-5 xl:text-2xl">
            Early sepsis warning and continuous medicine safety for hospitals
          </p>
        </header>

        <main
          key={`${pathname}-card`}
          className="animate-auth-card max-h-[94vh] w-full overflow-y-auto rounded-3xl bg-white p-5 shadow-2xl sm:p-6 lg:max-w-[460px] xl:p-7"
        >
          {children}
        </main>
      </div>
    </div>
  )
}
