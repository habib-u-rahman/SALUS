// Sign-in screen: email + password, remember me, redirect by role/status.
// Belongs to: Module 9 Login & Role-Based Access.

import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Notice from '../../components/auth/Notice.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { destinationFor, useAuth } from '../../context/AuthContext.jsx'
import { errorCode, errorMessage } from '../../services/authApi.js'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function SignIn() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const { state } = useLocation()
  const notice = state?.passwordReset
    ? 'Password updated. Please sign in with your new password.'
    : state?.verified
      ? 'Email verified. Please sign in.'
      : ''
  const [form, setForm] = useState({ email: '', password: '', remember: false })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const set = (field) => (e) =>
    setForm((f) => ({ ...f, [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  async function onSubmit(e) {
    e.preventDefault()
    const next = {}
    if (!EMAIL_RE.test(form.email.trim())) next.email = 'Enter a valid email address.'
    if (!form.password) next.password = 'Enter your password.'
    setErrors(next)
    setFormError('')
    if (Object.keys(next).length) return

    setLoading(true)
    try {
      const user = await login(form.email.trim(), form.password, form.remember)
      // Return to the page they were sent away from, but only inside their own area.
      const from = state?.from?.pathname
      const homeArea = `/${user.role}/`
      const to = user.status === 'active' && from?.startsWith(homeArea) ? from : destinationFor(user)
      navigate(to, { replace: true, state: { email: user.email, role: user.role } })
    } catch (err) {
      // The backend already emailed a fresh code for this case - let them enter it.
      if (errorCode(err) === 'email_not_verified') {
        navigate('/verify-email', { state: { email: form.email.trim() } })
        return
      }
      setFormError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4 xl:space-y-5">
      <div>
        <h1 className="font-display text-3xl font-semibold tracking-tight xl:text-[40px]">Sign in</h1>
        <p className="mt-2 text-base text-muted xl:text-lg">Enter your details to continue</p>
      </div>

      <Notice>{notice}</Notice>

      <TextField
        label="Email address"
        type="email"
        autoComplete="email"
        placeholder="name@hospital.com"
        value={form.email}
        onChange={set('email')}
        error={errors.email}
      />
      <TextField
        label="Password"
        type="password"
        autoComplete="current-password"
        placeholder="Enter your password"
        value={form.password}
        onChange={set('password')}
        error={errors.password}
        action={
          <Link to="/forgot-password" className="text-sm font-medium text-brand-700 hover:underline xl:text-[15px]">
            Forgot password?
          </Link>
        }
      />

      <Checkbox checked={form.remember} onChange={set('remember')}>
        Remember me
      </Checkbox>

      <FormError>{formError}</FormError>
      <Button type="submit" loading={loading}>
        Sign in
      </Button>

      <p className="text-center text-sm text-muted xl:text-base">
        Don&apos;t have an account?{' '}
        <Link to="/register" className="font-medium text-brand-700 hover:underline">
          Create account
        </Link>
      </p>
    </form>
  )
}
