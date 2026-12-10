// Labelled text input with an inline error message and an optional action
// (e.g. the "Forgot password?" link) shown on the label row.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { useId } from 'react'

export default function TextField({ label, error, action, className = '', ...props }) {
  const id = useId()
  return (
    <div className={className}>
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-sm font-medium text-ink xl:text-[15px]">
          {label}
        </label>
        {action}
      </div>
      <input
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`h-12 w-full rounded-xl border bg-white px-4 text-base text-ink outline-none transition placeholder:text-slate-400 focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15 xl:h-14 ${
          error ? 'border-danger' : 'border-line'
        }`}
        {...props}
      />
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-1 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
