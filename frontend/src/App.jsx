// Top-level route table: public auth screens plus the four role areas,
// each wrapped in AppLayout. Belongs to: shared infrastructure (frontend
// composition root), built on top of Module 9 Login & Role-Based Access.

import { Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout.jsx'
import AuthLayout from './layouts/AuthLayout.jsx'
import Home from './pages/Home.jsx'
import { PublicOnly, RequireRole } from './routes/guards.jsx'
import {
  adminRoutes,
  authRoutes,
  doctorRoutes,
  nurseRoutes,
  patientRoutes,
} from './routes/index.jsx'

// Each role area and the one role allowed into it.
const roleAreas = [
  ['patient', patientRoutes],
  ['nurse', nurseRoutes],
  ['doctor', doctorRoutes],
  ['admin', adminRoutes],
]

// Auth pages that signed-in users should not see again.
const PUBLIC_ONLY = ['/sign-in', '/register', '/forgot-password']

function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />

      {authRoutes.map(({ path, element }) => (
        <Route
          key={path}
          path={path}
          element={
            <AuthLayout>
              {PUBLIC_ONLY.includes(path) ? <PublicOnly>{element}</PublicOnly> : element}
            </AuthLayout>
          }
        />
      ))}

      {roleAreas.flatMap(([role, routes]) =>
        routes.map(({ path, element }) => (
          <Route
            key={path}
            path={path}
            element={
              <RequireRole role={role}>
                <AppLayout>{element}</AppLayout>
              </RequireRole>
            }
          />
        )),
      )}

      <Route path="*" element={<Home />} />
    </Routes>
  )
}

export default App
