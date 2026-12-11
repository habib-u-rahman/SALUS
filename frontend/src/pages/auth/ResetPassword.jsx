// Set a new password. Opened from the emailed link: /reset-password?token=...
// Belongs to: Module 9 Login & Role-Based Access.

import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Button from '../../components/ui/Button.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { errorMessage, resetPassword } from '../../services/authApi.js'
import { PASSWORD_HINT, passwordError } from '../../utils/password.js'

export default function ResetPassword() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const navigate = useNavigate()

  const [form, setForm] = useState({ password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  async function onSubmit(e) {
    e.preventDefault()
    const next = {}
    const pw = passwordError(form.password)
    if (pw) next.password = pw
    if (form.confirm !== form.password) next.confirm = 'Passwords do not match.'
    setErrors(next)
    setFormError('')
    if (Object.keys(next).length) return

    setLoading(true)
    try {
      await resetPassword({ token, newPassword: form.password, confirmNewPassword: form.confirm })
      navigate('/sign-in', { state: { passwordReset: true } })
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  // Opened without the token from the email.
  if (!token) {
    return (
      <div className="space-y-4">
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Link not valid</h1>
        <p className="text-sm text-muted xl:text-base">
          This password reset link is missing or incomplete. Please request a new one.
        </p>
        <Link to="/forgot-password" className="block text-center text-sm font-medium text-brand-700 hover:underline xl:text-base">
          Request a new link
        </Link>
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-3 xl:space-y-4">
      <div>
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Set a new password</h1>
        <p className="mt-1.5 text-sm text-muted xl:text-base">
          Your new password must be different from your previous one.
        </p>
      </div>

      <div>
        <TextField
          label="New password"
          type="password"
          autoComplete="new-password"
          placeholder="Enter new password"
          value={form.password}
          onChange={set('password')}
          error={errors.password}
        />
        {!errors.password && <p className="mt-2 text-sm text-muted">{PASSWORD_HINT}</p>}
      </div>
      <TextField
        label="Confirm new password"
        type="password"
        autoComplete="new-password"
        placeholder="Re-enter new password"
        value={form.confirm}
        onChange={set('confirm')}
        error={errors.confirm}
      />

      <FormError>{formError}</FormError>
      <Button type="submit" loading={loading}>
        Reset password
      </Button>
    </form>
  )
}
