// Auth API calls (login, register, verify email, resend code, password reset).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
//
// CONTRACT (backend/app/modules/m09_auth_rbac/routes/auth.py, schemas/auth.py).
// Every error response has the shape {"error": {"code", "message", "fields"?}}
// - see errorMessage/errorFields.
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
//   GET  /users/me                             -> user
//   TokenResponse = {access_token, refresh_token, token_type, expires_in, user}
//   user   = {id, full_name, email, role, status, ward}
//   role   = patient | doctor | nurse | admin
//   status = pending_verification | pending_approval | needs_info | active | rejected | suspended

import api from './api.js'

// Turns an axios error into one readable message.
// Errors are {"error": {"code", "message", "fields"?}}; see errors.py.
export function errorMessage(err, fallback = 'Something went wrong. Please try again.') {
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

// Form options for registration: gender choices and the department/ward lists.
export async function getAuthOptions() {
  const { data } = await api.get('/auth/options')
  return data
}

export async function login({ email, password, rememberMe = false }) {
  const { data } = await api.post('/auth/login', { email, password, remember_me: rememberMe })
  return data
}

export async function register(payload) {
  const { data } = await api.post('/auth/register', payload)
  return data
}

export async function verifyEmail({ email, code }) {
  const { data } = await api.post('/auth/verify-email', { email, code })
  return data
}

export async function resendCode({ email }) {
  await api.post('/auth/resend-code', { email })
}

// Forgot password: asks the backend to email a reset link containing a token.
// Always resolves, so the response never reveals whether an account exists.
export async function forgotPassword({ email }) {
  await api.post('/auth/forgot-password', { email })
}

// Reset password: the token comes from the emailed link (?token=...).
// 400 with error.code "invalid_token" when the token is bad/expired.
export async function resetPassword({ token, newPassword, confirmNewPassword }) {
  await api.post('/auth/reset-password', {
    token,
    new_password: newPassword,
    confirm_new_password: confirmNewPassword,
  })
}

// The signed-in user, fresh from the server (role/status may have changed).
export async function me() {
  const { data } = await api.get('/users/me')
  return data
}

// Logout: tell the backend to revoke the refresh token. Best effort only:
// the user is signed out locally even if this call fails.
export async function logout({ refresh_token }) {
  if (!refresh_token) return
  await api.post('/auth/logout', { refresh_token })
}
