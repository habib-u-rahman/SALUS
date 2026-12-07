// Shared layout for logged-in screens (patient/nurse/doctor/admin): a
// sidebar for navigation plus a content area.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side), reused by
// every role's pages.

export default function AppLayout({ children }) {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <aside className="w-56 shrink-0 border-r border-gray-200 bg-white p-4">
        {/* TODO: role-based nav links (patient/nurse/doctor/admin) */}
        <div className="font-semibold text-gray-800">SALUS</div>
      </aside>
      <main className="flex-1 p-6">{children}</main>
    </div>
  )
}
