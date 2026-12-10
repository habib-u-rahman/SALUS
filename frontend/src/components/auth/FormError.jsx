// Red banner for errors that belong to the whole form (e.g. wrong password).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

export default function FormError({ children }) {
  if (!children) return null
  return (
    <p role="alert" className="rounded-lg border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
      {children}
    </p>
  )
}
