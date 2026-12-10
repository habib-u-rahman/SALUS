// Auth API calls (login, register, verify email, resend code).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
//
// MOCK MODE: lets the screens run without a backend. ON unless
// VITE_MOCK_AUTH=false (the default now that the real backend exists).
//   - login: role comes from the email ("doctor@..", "nurse@..", "admin@..",
//     anything else = patient). Password "wrong" simulates a bad password.
//   - verify email: the correct code is 123456.
//
// REAL CONTRACT (backend/app/modules/m09_auth_rbac/routes/auth.py,
// schemas/auth.py). Every error response has the shape
// {"error": {"code", "message", "fields"?}} - see errorMessage/errorFields.
//   GET  /auth/options                                -> {genders, departments, wards}
//   POST /auth/register     {role: "patient", full_name, email, mobile_number,
//                             password, confirm_password, date_of_birth,
//                             gender, accepted_disclaimer}
//                        or  {role: "doctor"|"nurse", ..., pmdc_number|staff_id,
//                             department_id|ward_id, accepted_terms}
//                            -> {user_id, email, status, next, resend_available_in}
//   POST /auth/verify-email {email, code} -> {status, next, access_token?,
//                             refresh_token?, token_type?, expires_in?, user?}
//                            (tokens/user present only when a patient is auto-signed-in)
//   POST /auth/resend-code  {email}            -> {message}
//   POST /auth/login        {email, password, remember_me} -> TokenResponse
//   POST /auth/refresh      {refresh_token}    -> TokenResponse   (used by api.js on 401)
//   POST /auth/logout       {refresh_token}    -> {message}   (revokes the refresh token)
//   POST /auth/forgot-password {email}         -> {message}
//   POST /auth/reset-password  {token, new_password, confirm_new_password} -> {message}
//   TokenResponse = {access_token, refresh_token, token_type, expires_in, user}
//   user   = {id, full_name, email, role, status, ward}
//   role   = patient | doctor | nurse | admin
//   status = pending_verification | pending_approval | needs_info | active | rejected | suspended

import api from './api.js'

const MOCK = import.meta.env.VITE_MOCK_AUTH === 'true'
const wait = (ms = 600) => new Promise((r) => setTimeout(r, ms))

const MOCK_GENDERS = ['male', 'female', 'other', 'prefer_not_to_say']
const MOCK_DEPARTMENTS = ['Cardiology', 'Internal Medicine', 'Surgery', 'Paediatrics'].map((name, i) => ({
  id: `mock-dept-${i}`,
  name,
}))
const MOCK_WARDS = ['Emergency', 'ICU', 'General Ward', 'Maternity'].map((name, i) => ({
  id: `mock-ward-${i}`,
  name,
}))

// Turns an axios error into one readable message.
// Real errors are {"error": {"code", "message", "fields"?}}; see errors.py.
export function errorMessage(err, fallback = 'Something went wrong. Please try again.') {
  if (err?.isMock) return err.message
  const message = err?.response?.data?.error?.message
  if (typeof message === 'string') return message
  if (!err?.response) return 'Cannot reach the server. Please check your connection.'
  return fallback
}

// {field: message} for validation/conflict errors (e.g. {email: "..."}), or {}.
export function errorFields(err) {
  return err?.response?.data?.error?.fields ?? {}
}

// Machine-readable error code (e.g. "email_not_verified", "account_locked"), or undefined.
export function errorCode(err) {
  return err?.response?.data?.error?.code
}

function mockError(message, code) {
  return Object.assign(new Error(message), { isMock: true, code })
}

function roleFromEmail(email) {
  const name = email.split('@')[0].toLowerCase()
  if (name.includes('admin')) return 'admin'
  if (name.includes('doctor')) return 'doctor'
  if (name.includes('nurse')) return 'nurse'
  return 'patient'
}

// Form options for registration: gender choices and the department/ward lists.
export async function getAuthOptions() {
  if (MOCK) {
    await wait(200)
    return { genders: MOCK_GENDERS, departments: MOCK_DEPARTMENTS, wards: MOCK_WARDS }
  }
  const { data } = await api.get('/auth/options')
  return data
}

export async function login({ email, password, rememberMe = false }) {
  if (MOCK) {
    await wait()
    if (password === 'wrong') throw mockError('Incorrect email or password.')
    return {
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
      user: { id: 1, email, full_name: 'Demo User', role: roleFromEmail(email), status: 'active' },
    }
  }
  const { data } = await api.post('/auth/login', { email, password, remember_me: rememberMe })
  return data
}

export async function register(payload) {
  if (MOCK) {
    await wait()
    return { email: payload.email, status: 'pending_verification', next: 'verify_email' }
  }
  const { data } = await api.post('/auth/register', payload)
  return data
}

export async function verifyEmail({ email, code }) {
  if (MOCK) {
    await wait()
    if (code !== '123456') throw mockError('That code is incorrect or has expired.')
    if (roleFromEmail(email) === 'patient') {
      return {
        status: 'active',
        next: 'patient_home',
        access_token: 'mock-access-token',
        refresh_token: 'mock-refresh-token',
        user: { id: 1, email, full_name: 'Demo User', role: 'patient', status: 'active' },
      }
    }
    return { status: 'pending_approval', next: 'account_under_review' }
  }
  const { data } = await api.post('/auth/verify-email', { email, code })
  return data
}

export async function resendCode({ email }) {
  if (MOCK) {
    await wait(300)
    return
  }
  await api.post('/auth/resend-code', { email })
}

// Forgot password: asks the backend to email a reset link containing a token.
// Always resolves (204-equivalent), so the response never reveals whether an account exists.
export async function forgotPassword({ email }) {
  if (MOCK) {
    await wait()
    return
  }
  await api.post('/auth/forgot-password', { email })
}

// Reset password: the token comes from the emailed link (?token=...).
// 400 with error.code "invalid_token" when the token is bad/expired.
export async function resetPassword({ token, newPassword, confirmNewPassword }) {
  if (MOCK) {
    await wait()
    if (token === 'expired') throw mockError('This reset link is invalid or has expired.')
    return
  }
  await api.post('/auth/reset-password', {
    token,
    new_password: newPassword,
    confirm_new_password: confirmNewPassword,
  })
}

// Logout: tell the backend to revoke the refresh token. Best effort only:
// the user is signed out locally even if this call fails.
export async function logout({ refresh_token }) {
  if (MOCK || !refresh_token) return
  await api.post('/auth/logout', { refresh_token })
}
