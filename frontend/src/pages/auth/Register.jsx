// Registration: pick a role (patient / doctor / nurse), fill in the details.
// Doctors and nurses also give a licence number and department, and their
// account stays "pending approval" until an admin approves it.
// Belongs to: Module 9 Login & Role-Based Access.

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import SelectField from '../../components/ui/SelectField.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { errorMessage, register } from '../../services/authApi.js'
import { passwordError } from '../../utils/password.js'

const ROLES = [
  { value: 'patient', label: 'Patient' },
  { value: 'doctor', label: 'Doctor' },
  { value: 'nurse', label: 'Nurse' },
]

// Licence field differs by role. Placeholder formats are assumptions: confirm
// with the backend licence check (Module 9 services/licence_check.py).
const LICENCE = {
  doctor: { label: 'PMDC number', placeholder: 'e.g. 12345-P', pattern: /^\d{3,7}-?[A-Za-z]$/ },
  nurse: { label: 'PNC number', placeholder: 'e.g. 12345', pattern: /^[A-Za-z0-9-]{4,15}$/ },
}

const DEPARTMENTS = [
  'Emergency',
  'Intensive Care (ICU)',
  'Internal Medicine',
  'Cardiology',
  'Pulmonology',
  'Nephrology',
  'Surgery',
  'Paediatrics',
  'Other',
]

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
// Pakistani mobile: 03XXXXXXXXX or +923XXXXXXXXX (spaces and dashes allowed).
const MOBILE_RE = /^(\+92|0)3\d{9}$/

const EMPTY = {
  role: 'patient',
  fullName: '',
  email: '',
  mobile: '',
  licence: '',
  department: '',
  password: '',
  confirm: '',
  agree: false,
}

export default function Register() {
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const isStaff = form.role !== 'patient'

  const set = (field) => (e) =>
    setForm((f) => ({ ...f, [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  function validate() {
    const e = {}
    if (form.fullName.trim().length < 3) e.fullName = 'Enter your full name.'
    if (!EMAIL_RE.test(form.email.trim())) e.email = 'Enter a valid email address.'
    if (!MOBILE_RE.test(form.mobile.replace(/[\s-]/g, ''))) e.mobile = 'Use the format 03XX XXXXXXX.'
    if (isStaff) {
      if (!LICENCE[form.role].pattern.test(form.licence.trim())) {
        e.licence = `Enter a valid ${LICENCE[form.role].label}.`
      }
      if (!form.department) e.department = 'Select your department.'
    }
    const pw = passwordError(form.password)
    if (pw) e.password = pw
    if (form.confirm !== form.password) e.confirm = 'Passwords do not match.'
    if (!form.agree) e.agree = 'You must accept the Terms and Privacy Policy.'
    return e
  }

  async function onSubmit(ev) {
    ev.preventDefault()
    const next = validate()
    setErrors(next)
    setFormError('')
    if (Object.keys(next).length) return

    setLoading(true)
    try {
      const email = form.email.trim().toLowerCase()
      await register({
        full_name: form.fullName.trim(),
        email,
        mobile: form.mobile.replace(/[\s-]/g, ''),
        password: form.password,
        role: form.role,
        ...(isStaff && { licence_number: form.licence.trim(), department: form.department }),
      })
      navigate('/verify-email', { state: { email, role: form.role } })
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-3 xl:space-y-4">
      <div>
        <h1 className="font-display text-3xl font-semibold tracking-tight xl:text-[40px]">Create account</h1>
        <p className="mt-2 text-base text-muted xl:text-lg">Choose your role and fill in your details</p>
      </div>

      <fieldset>
        <legend className="mb-1.5 text-sm font-medium text-ink xl:text-[15px]">I am a</legend>
        <div className="grid grid-cols-3 gap-3" role="radiogroup">
          {ROLES.map(({ value, label }) => {
            const active = form.role === value
            return (
              <button
                key={value}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setForm((f) => ({ ...f, role: value, licence: '', department: '' }))}
                className={`h-11 rounded-xl border text-base transition xl:h-14 ${
                  active
                    ? 'border-brand-600 bg-brand-50 font-medium text-brand-800 ring-1 ring-brand-600'
                    : 'border-line bg-white text-ink hover:bg-slate-50'
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
      </fieldset>

      <TextField
        label="Full name"
        autoComplete="name"
        placeholder="As on your CNIC"
        value={form.fullName}
        onChange={set('fullName')}
        error={errors.fullName}
      />

      <div className="grid gap-3 sm:grid-cols-2 sm:gap-4">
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
          label="Mobile number"
          type="tel"
          autoComplete="tel"
          placeholder="03XX XXXXXXX"
          value={form.mobile}
          onChange={set('mobile')}
          error={errors.mobile}
        />

        {isStaff && (
          <>
            <TextField
              label={LICENCE[form.role].label}
              placeholder={LICENCE[form.role].placeholder}
              value={form.licence}
              onChange={set('licence')}
              error={errors.licence}
            />
            <SelectField
              label="Department"
              placeholder="Select department"
              options={DEPARTMENTS}
              value={form.department}
              onChange={set('department')}
              error={errors.department}
              required
            />
          </>
        )}

        <TextField
          label="Password"
          type="password"
          autoComplete="new-password"
          placeholder="8+ characters"
          value={form.password}
          onChange={set('password')}
          error={errors.password}
        />
        <TextField
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          placeholder="Type it again"
          value={form.confirm}
          onChange={set('confirm')}
          error={errors.confirm}
        />
      </div>

      <Checkbox checked={form.agree} onChange={set('agree')} error={errors.agree}>
        I agree to the Terms and Privacy Policy.
        {isStaff && ' My account will be active after admin approval.'}
      </Checkbox>

      <FormError>{formError}</FormError>
      <Button type="submit" loading={loading}>
        Create account
      </Button>

      <p className="text-center text-sm text-muted xl:text-base">
        Already have an account?{' '}
        <Link to="/sign-in" className="font-medium text-brand-700 hover:underline">
          Sign in
        </Link>
      </p>
    </form>
  )
}
