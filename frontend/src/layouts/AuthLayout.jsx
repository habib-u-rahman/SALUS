// Shared layout for sign-in/register/verify/reset screens: centered card,
// no sidebar.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

export default function AuthLayout({ children }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="w-full max-w-md rounded-lg bg-white p-8 shadow">
        {children}
      </div>
    </div>
  )
}
