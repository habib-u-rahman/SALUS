// Shown to doctors/nurses whose account is waiting for admin approval.
// Belongs to: Module 9 Login & Role-Based Access.

import { Link, useLocation } from 'react-router-dom'
import { buttonStyles } from '../../components/ui/buttonStyles.js'

const LICENCE_NAME = { doctor: 'PMDC', nurse: 'PNC' }

export default function UnderReview() {
  const { state } = useLocation()
  const licence = LICENCE_NAME[state?.role]

  return (
    <div className="space-y-5">
      <div className="flex size-[72px] items-center justify-center rounded-full bg-[#fdf1d3] xl:size-[88px]">
        <svg viewBox="0 0 24 24" className="size-8 text-[#b8690a] xl:size-10" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
      </div>

      <div>
        <h1 className="font-display text-3xl font-semibold tracking-tight xl:text-[40px]">Account under review</h1>
        <p className="mt-3 text-base text-muted xl:text-lg">
          Thank you for registering. An administrator will check your {licence ? `${licence} ` : ''}
          registration number before your account is activated. We will email you once it is approved.
        </p>
      </div>

      <p className="inline-block rounded-full bg-[#fdf1d3] px-5 py-2.5 text-sm font-medium text-[#9a5b0b] xl:text-base">
        Status: Pending administrator approval
      </p>

      <Link to="/sign-in" className={buttonStyles.outline}>
        Back to sign in
      </Link>
    </div>
  )
}
