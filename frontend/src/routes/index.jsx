// Role-based route table: maps each role to the pages it can reach.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
// TODO: wrap role routes in a <RequireRole role="..."> guard once
// AuthContext actually knows the logged-in user's role.

import AgentMonitor from '../pages/admin/AgentMonitor.jsx'
import AdminOverview from '../pages/admin/AdminOverview.jsx'
import ForgotPassword from '../pages/auth/ForgotPassword.jsx'
import Register from '../pages/auth/Register.jsx'
import ResetPassword from '../pages/auth/ResetPassword.jsx'
import SignIn from '../pages/auth/SignIn.jsx'
import UnderReview from '../pages/auth/UnderReview.jsx'
import VerifyEmail from '../pages/auth/VerifyEmail.jsx'
import AlertDetail from '../pages/doctor/AlertDetail.jsx'
import DoctorDashboard from '../pages/doctor/DoctorDashboard.jsx'
import BedDetail from '../pages/nurse/BedDetail.jsx'
import NurseStation from '../pages/nurse/NurseStation.jsx'
import MedicineRecognition from '../pages/patient/MedicineRecognition.jsx'
import PatientHome from '../pages/patient/PatientHome.jsx'

export const authRoutes = [
  { path: '/sign-in', element: <SignIn /> },
  { path: '/register', element: <Register /> },
  { path: '/verify-email', element: <VerifyEmail /> },
  { path: '/under-review', element: <UnderReview /> },
  { path: '/forgot-password', element: <ForgotPassword /> },
  { path: '/reset-password', element: <ResetPassword /> },
]

export const patientRoutes = [
  { path: '/patient/home', element: <PatientHome /> },
  { path: '/patient/medicine-recognition', element: <MedicineRecognition /> },
]

export const nurseRoutes = [
  { path: '/nurse/station', element: <NurseStation /> },
  { path: '/nurse/beds/:bedId', element: <BedDetail /> },
]

export const doctorRoutes = [
  { path: '/doctor/dashboard', element: <DoctorDashboard /> },
  { path: '/doctor/alerts/:alertId', element: <AlertDetail /> },
]

export const adminRoutes = [
  { path: '/admin/overview', element: <AdminOverview /> },
  { path: '/admin/agents', element: <AgentMonitor /> },
]
