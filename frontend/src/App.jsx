// Top-level route table: public auth screens plus the four role areas,
// each wrapped in AppLayout. Belongs to: shared infrastructure (frontend
// composition root), built on top of Module 9 Login & Role-Based Access.

import { Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout.jsx'
import AuthLayout from './layouts/AuthLayout.jsx'
import Home from './pages/Home.jsx'
import {
  adminRoutes,
  authRoutes,
  doctorRoutes,
  nurseRoutes,
  patientRoutes,
} from './routes/index.jsx'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />

      {authRoutes.map(({ path, element }) => (
        <Route key={path} path={path} element={<AuthLayout>{element}</AuthLayout>} />
      ))}

      {[...patientRoutes, ...nurseRoutes, ...doctorRoutes, ...adminRoutes].map(
        ({ path, element }) => (
          <Route key={path} path={path} element={<AppLayout>{element}</AppLayout>} />
        ),
      )}
    </Routes>
  )
}

export default App
