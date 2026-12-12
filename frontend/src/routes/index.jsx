// Role-based route table: maps each role to the pages it can reach.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
// The role guards themselves are applied in App.jsx (see routes/guards.jsx).

import AccountRequests from '../pages/admin/AccountRequests.jsx'
import AdminOverview from '../pages/admin/AdminOverview.jsx'
import AlertSettings from '../pages/admin/AlertSettings.jsx'
import AuditLog from '../pages/admin/AuditLog.jsx'
import MonitorFeed from '../pages/admin/MonitorFeed.jsx'
import Users from '../pages/admin/Users.jsx'
import ForgotPassword from '../pages/auth/ForgotPassword.jsx'
import Register from '../pages/auth/Register.jsx'
import ResetPassword from '../pages/auth/ResetPassword.jsx'
import SignIn from '../pages/auth/SignIn.jsx'
import UnderReview from '../pages/auth/UnderReview.jsx'
import VerifyEmail from '../pages/auth/VerifyEmail.jsx'
import AlertDetail from '../pages/doctor/AlertDetail.jsx'
import AlertsPage from '../pages/doctor/AlertsPage.jsx'
import DoctorDashboard from '../pages/doctor/DoctorDashboard.jsx'
import NurseStation from '../pages/nurse/NurseStation.jsx'
import PatientHome from '../pages/patient/PatientHome.jsx'
import PatientView from '../pages/shared/PatientView.jsx'

export const authRoutes = [
  { path: '/sign-in', element: <SignIn /> },
  { path: '/register', element: <Register /> },
  { path: '/verify-email', element: <VerifyEmail /> },
  { path: '/under-review', element: <UnderReview /> },
  { path: '/forgot-password', element: <ForgotPassword /> },
  { path: '/reset-password', element: <ResetPassword /> },
]

export const patientRoutes = [{ path: '/patient/home', element: <PatientHome /> }]

export const nurseRoutes = [
  { path: '/nurse/station', element: <NurseStation /> },
  { path: '/nurse/alerts', element: <AlertsPage /> },
  { path: '/nurse/alerts/:alertId', element: <AlertDetail /> },
  { path: '/nurse/patients/:patientId', element: <PatientView /> },
]

export const doctorRoutes = [
  { path: '/doctor/dashboard', element: <DoctorDashboard /> },
  { path: '/doctor/alerts', element: <AlertsPage /> },
  { path: '/doctor/alerts/:alertId', element: <AlertDetail /> },
  { path: '/doctor/patients/:patientId', element: <PatientView /> },
  { path: '/doctor/demo-generator', element: <MonitorFeed /> },
]

export const adminRoutes = [
  { path: '/admin/overview', element: <AdminOverview /> },
  { path: '/admin/account-requests', element: <AccountRequests /> },
  { path: '/admin/users', element: <Users /> },
  { path: '/admin/demo-generator', element: <MonitorFeed /> },
  { path: '/admin/settings', element: <AlertSettings /> },
  { path: '/admin/audit-log', element: <AuditLog /> },
]
