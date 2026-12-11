// Labelled text input with an inline error message and an optional action
// (e.g. the "Forgot password?" link) shown on the label row.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { useId } from 'react'

export default function TextField({ label, error, action, className = '', ...props }) {
  const id = useId()
  return (
    <div className={className}>
      <div className="mb-1 flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-sm font-medium text-ink">
          {label}
        </label>
        {action}
      </div>
      <input
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`h-10 w-full rounded-xl border bg-white px-3.5 text-sm text-ink outline-none transition placeholder:text-slate-400 focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15 xl:h-11 xl:px-4 xl:text-base ${
          error ? 'border-danger' : 'border-line'
        }`}
        {...props}
      />
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-0.5 text-xs text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
