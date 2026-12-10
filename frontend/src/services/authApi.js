// Auth API calls (login, register, verify email, resend code).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).
//
// MOCK MODE: until the backend auth endpoints exist, this file fakes them so
// the screens can be built and demoed. It is ON unless VITE_MOCK_AUTH=false.
//   - login: role comes from the email ("doctor@..", "nurse@..", "admin@..",
//     anything else = patient). Password "wrong" simulates a bad password.
//   - verify email: the correct code is 123456.
//
// PROPOSED REAL CONTRACT (to agree with whoever builds the backend, Module 9):
//   POST /auth/login        {email, password} -> {access_token, refresh_token, user}
//   POST /auth/register     {full_name, email, mobile, password, role,
//                            licence_number?, department?} -> {email, status}
//   POST /auth/verify-email {email, code}      -> {status}   (status: see below)
//   POST /auth/resend-code  {email}            -> 204
//   POST /auth/refresh      {refresh_token}    -> {access_token, refresh_token?}   (used by api.js on 401)
//   POST /auth/logout       {refresh_token}    -> 204   (revokes the refresh token)
//   user = {id, email, full_name, role, status}
//   role   = patient | doctor | nurse | admin
//   status = pending_verification | pending_approval | active | suspended

import api from './api.js'

const MOCK = import.meta.env.VITE_MOCK_AUTH !== 'false'
const wait = (ms = 600) => new Promise((r) => setTimeout(r, ms))

// Turns an axios error into one readable message.
export function errorMessage(err, fallback = 'Something went wrong. Please try again.') {
  if (err?.isMock) return err.message
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (!err?.response) return 'Cannot reach the server. Please check your connection.'
  return fallback
}

function mockError(message) {
  return Object.assign(new Error(message), { isMock: true })
}

function roleFromEmail(email) {
  const name = email.split('@')[0].toLowerCase()
  if (name.includes('admin')) return 'admin'
  if (name.includes('doctor')) return 'doctor'
  if (name.includes('nurse')) return 'nurse'
  return 'patient'
}

export async function login({ email, password }) {
  if (MOCK) {
    await wait()
    if (password === 'wrong') throw mockError('Incorrect email or password.')
    return {
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
      user: { id: 1, email, full_name: 'Demo User', role: roleFromEmail(email), status: 'active' },
    }
  }
  const { data } = await api.post('/auth/login', { email, password })
  return data
}

export async function register(payload) {
  if (MOCK) {
    await wait()
    return { email: payload.email, status: 'pending_verification' }
  }
  const { data } = await api.post('/auth/register', payload)
  return data
}

export async function verifyEmail({ email, code }) {
  if (MOCK) {
    await wait()
    if (code !== '123456') throw mockError('That code is incorrect or has expired.')
    return { status: 'active' }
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
// Proposed: POST /auth/forgot-password {email} -> 204 (always 204, so the
// response never reveals whether an account exists).
export async function forgotPassword({ email }) {
  if (MOCK) {
    await wait()
    return
  }
  await api.post('/auth/forgot-password', { email })
}

// Reset password: the token comes from the emailed link (?token=...).
// Proposed: POST /auth/reset-password {token, password} -> 204
// (400 with detail "invalid or expired" when the token is bad).
export async function resetPassword({ token, password }) {
  if (MOCK) {
    await wait()
    if (token === 'expired') throw mockError('This reset link is invalid or has expired.')
    return
  }
  await api.post('/auth/reset-password', { token, password })
}

// Logout: tell the backend to revoke the refresh token. Best effort only:
// the user is signed out locally even if this call fails.
export async function logout({ refresh_token }) {
  if (MOCK || !refresh_token) return
  await api.post('/auth/logout', { refresh_token })
}
