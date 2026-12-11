// Labelled dropdown that looks like TextField. `options` is a list of strings,
// or a list of {value, label} for when the label shown isn't the value sent.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { useId } from 'react'

export default function SelectField({ label, error, options, placeholder, className = '', ...props }) {
  const id = useId()
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-ink">
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          aria-invalid={Boolean(error)}
          className={`h-10 w-full appearance-none rounded-xl border bg-white px-3.5 pr-10 text-sm text-ink outline-none transition invalid:text-slate-400 focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15 xl:h-11 xl:px-4 xl:text-base ${
            error ? 'border-danger' : 'border-line'
          }`}
          {...props}
        >
          <option value="" disabled>
            {placeholder}
          </option>
          {options.map((o) => {
            const value = typeof o === 'string' ? o : o.value
            const label = typeof o === 'string' ? o : o.label
            return (
              <option key={value} value={value} className="text-ink">
                {label}
              </option>
            )
          })}
        </select>
        <svg
          className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-muted"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M5.5 7.5 10 12l4.5-4.5-1.1-1.1L10 9.8 6.6 6.4z" />
        </svg>
      </div>
      {error && (
        <p role="alert" className="mt-0.5 text-xs text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
