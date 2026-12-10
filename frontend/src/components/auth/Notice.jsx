// Green confirmation banner (e.g. "Email verified. Please sign in.").
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

export default function Notice({ children }) {
  if (!children) return null
  return (
    <p role="status" className="rounded-lg border border-emerald-600/30 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
      {children}
    </p>
  )
}
