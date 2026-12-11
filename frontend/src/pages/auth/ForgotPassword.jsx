// Forgot password: enter your email, we send a reset link.
// The confirmation never says whether the email has an account.
// Belongs to: Module 9 Login & Role-Based Access.

import { useState } from 'react'
import { Link } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Button from '../../components/ui/Button.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { errorMessage, forgotPassword } from '../../services/authApi.js'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(false)

  async function onSubmit(e) {
    e.preventDefault()
    setFormError('')
    if (!EMAIL_RE.test(email.trim())) return setError('Enter a valid email address.')
    setError('')
    setLoading(true)
    try {
      await forgotPassword({ email: email.trim().toLowerCase() })
      setSent(true)
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  if (sent) {
    return (
      <div className="space-y-4">
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Check your email</h1>
        <p className="text-sm text-muted xl:text-base">
          If an account exists for <span className="break-all font-medium text-ink">{email.trim()}</span>, we have
          sent a link to reset your password. The link works for a short time only.
        </p>
        <Link to="/sign-in" className="block text-center text-sm font-medium text-brand-700 hover:underline xl:text-base">
          Back to sign in
        </Link>
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-3 xl:space-y-4">
      <div>
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Forgot password?</h1>
        <p className="mt-1.5 text-sm text-muted xl:text-base">
          Enter your registered email and we will send you a link to reset your password.
        </p>
      </div>

      <TextField
        label="Email address"
        type="email"
        autoComplete="email"
        placeholder="name@hospital.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        error={error}
      />

      <FormError>{formError}</FormError>
      <Button type="submit" loading={loading}>
        Send reset link
      </Button>

      <p className="text-center">
        <Link to="/sign-in" className="text-sm font-medium text-brand-700 hover:underline xl:text-base">
          Back to sign in
        </Link>
      </p>
    </form>
  )
}
