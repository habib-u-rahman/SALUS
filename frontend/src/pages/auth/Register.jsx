// Registration: pick a role (patient / doctor / nurse), fill in the details.
// Doctors and nurses also give a licence number and department, and their
// account stays "pending approval" until an admin approves it.
// Belongs to: Module 9 Login & Role-Based Access.

import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import SelectField from '../../components/ui/SelectField.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { errorFields, errorMessage, getAuthOptions, register } from '../../services/authApi.js'
import { passwordError } from '../../utils/password.js'

const ROLES = [
  { value: 'patient', label: 'Patient' },
  { value: 'doctor', label: 'Doctor' },
  { value: 'nurse', label: 'Nurse' },
]

// Licence field differs by role - must match backend/.../schemas/validators.py.
const LICENCE = {
  doctor: { label: 'PMDC number', placeholder: 'e.g. 12345-P', pattern: /^\d{3,6}-[A-Za-z]{1,2}$/ },
  nurse: { label: 'Staff ID', placeholder: 'e.g. N-2290', pattern: /^[A-Za-z]{1,3}-\d{3,6}$/ },
}

const GENDER_LABELS = {
  male: 'Male',
  female: 'Female',
  other: 'Other',
  prefer_not_to_say: 'Prefer not to say',
}

// Backend field name -> this form's field name, for mapping validation errors back.
const FIELD_MAP = {
  mobile_number: 'mobile',
  confirm_password: 'confirm',
  pmdc_number: 'licence',
  staff_id: 'licence',
  department_id: 'department',
  ward_id: 'department',
  date_of_birth: 'dateOfBirth',
  accepted_disclaimer: 'agree',
  accepted_terms: 'agree',
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
// Pakistani mobile: 03XXXXXXXXX or +923XXXXXXXXX (spaces and dashes allowed).
const MOBILE_RE = /^(\+92|0)3\d{9}$/
const TODAY = new Date().toISOString().slice(0, 10)

const EMPTY = {
  role: 'patient',
  fullName: '',
  email: '',
  mobile: '',
  dateOfBirth: '',
  gender: '',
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
  const [options, setOptions] = useState({ genders: [], departments: [], wards: [] })

  useEffect(() => {
    getAuthOptions()
      .then(setOptions)
      .catch(() => {})
  }, [])

  const isStaff = form.role !== 'patient'
  const departmentChoices = form.role === 'doctor' ? options.departments : options.wards
  const genderChoices = (options.genders.length ? options.genders : Object.keys(GENDER_LABELS)).map((g) => ({
    value: g,
    label: GENDER_LABELS[g] ?? g,
  }))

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
      if (!form.department) e.department = `Select your ${form.role === 'doctor' ? 'department' : 'ward'}.`
    } else {
      if (!form.dateOfBirth) e.dateOfBirth = 'Enter your date of birth.'
      if (!form.gender) e.gender = 'Select your gender.'
    }
    const pw = passwordError(form.password)
    if (pw) e.password = pw
    if (form.confirm !== form.password) e.confirm = 'Passwords do not match.'
    if (!form.agree) e.agree = isStaff ? 'You must agree to the Terms and Privacy Policy.' : 'You must confirm you understand this.'
    return e
  }

  function buildPayload() {
    const base = {
      role: form.role,
      full_name: form.fullName.trim(),
      email: form.email.trim().toLowerCase(),
      mobile_number: form.mobile.replace(/[\s-]/g, ''),
      password: form.password,
      confirm_password: form.confirm,
    }
    if (form.role === 'patient') {
      return { ...base, date_of_birth: form.dateOfBirth, gender: form.gender, accepted_disclaimer: form.agree }
    }
    const licence = form.licence.trim().toUpperCase()
    if (form.role === 'doctor') {
      return { ...base, pmdc_number: licence, department_id: form.department, accepted_terms: form.agree }
    }
    return { ...base, staff_id: licence, ward_id: form.department, accepted_terms: form.agree }
  }

  async function onSubmit(ev) {
    ev.preventDefault()
    const next = validate()
    setErrors(next)
    setFormError('')
    if (Object.keys(next).length) return

    setLoading(true)
    try {
      const payload = buildPayload()
      await register(payload)
      navigate('/verify-email', { state: { email: payload.email, role: form.role } })
    } catch (err) {
      const backendFields = errorFields(err)
      if (Object.keys(backendFields).length) {
        const mapped = {}
        for (const [field, message] of Object.entries(backendFields)) {
          mapped[FIELD_MAP[field] ?? field] = message
        }
        setErrors((prev) => ({ ...prev, ...mapped }))
      }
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

        {isStaff ? (
          <>
            <TextField
              label={LICENCE[form.role].label}
              placeholder={LICENCE[form.role].placeholder}
              value={form.licence}
              onChange={set('licence')}
              error={errors.licence}
            />
            <SelectField
              label={form.role === 'doctor' ? 'Department' : 'Ward'}
              placeholder={`Select ${form.role === 'doctor' ? 'department' : 'ward'}`}
              options={departmentChoices.map((d) => ({ value: d.id, label: d.name }))}
              value={form.department}
              onChange={set('department')}
              error={errors.department}
              required
            />
          </>
        ) : (
          <>
            <TextField
              label="Date of birth"
              type="date"
              max={TODAY}
              value={form.dateOfBirth}
              onChange={set('dateOfBirth')}
              error={errors.dateOfBirth}
            />
            <SelectField
              label="Gender"
              placeholder="Select gender"
              options={genderChoices}
              value={form.gender}
              onChange={set('gender')}
              error={errors.gender}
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
        {isStaff ? (
          'I agree to the Terms and Privacy Policy. My account will be active after admin approval.'
        ) : (
          'I understand SALUS gives guidance only and is not a substitute for professional medical advice.'
        )}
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
