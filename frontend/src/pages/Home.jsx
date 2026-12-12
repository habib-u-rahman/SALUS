// Entry route "/": sends signed-in users to their role's home and everyone
// else to sign-in. Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { Navigate } from 'react-router-dom'
import { destinationFor, useAuth } from '../context/AuthContext.jsx'

export default function Home() {
  const { user } = useAuth()
  return <Navigate to={user ? destinationFor(user) : '/sign-in'} replace />
}
