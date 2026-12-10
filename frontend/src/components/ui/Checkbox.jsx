// Checkbox with a clickable label. `children` is the label content.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

export default function Checkbox({ children, error, className = '', ...props }) {
  return (
    <div className={className}>
      <label className="flex cursor-pointer items-start gap-3 text-sm text-ink xl:text-base">
        <input
          type="checkbox"
          className="mt-0.5 size-5 shrink-0 rounded border-line accent-brand-600"
          {...props}
        />
        <span>{children}</span>
      </label>
      {error && (
        <p role="alert" className="mt-1 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
