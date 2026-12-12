// Admission form for doctors: patient details, a free bed in the doctor's
// ward, and the responsible nurse. Admission itself is Module 8's
// POST /patients (the doctor becomes the attending doctor); the nurse is
// then assigned through the dashboard.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { useEffect, useState } from 'react'
import { Btn } from '../../components/ui/Card.jsx'
import { admitPatient, assignNurse, getAdmissionOptions } from '../../services/clinicalApi.js'
import { useAuth } from '../../context/AuthContext.jsx'
import { errorFields, errorMessage } from '../../services/authApi.js'

const input =
  'h-10 w-full rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15'

function Row({ label, error, children }) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-muted">{label}</span>
      <div className="mt-1">{children}</div>
      {error && <span className="mt-1 block text-xs text-danger">{error}</span>}
    </label>
  )
}

export default function AdmitPatientModal({ onClose, onAdmitted }) {
  const { user } = useAuth()
  const [options, setOptions] = useState(null)
  const [form, setForm] = useState({
    full_name: '', date_of_birth: '', sex: '', weight_kg: '', bed_id: '', nurse_id: '', admission_reason: '',
  })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    getAdmissionOptions().then(setOptions).catch((e) => setFormError(errorMessage(e)))
  }, [])

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setSaving(true)
    setErrors({})
    setFormError('')
    try {
      if (!form.full_name.trim() || !form.date_of_birth || !form.sex || !form.bed_id) {
        setFormError('Fill in name, date of birth, sex and bed.')
        return
      }
      const patient = await admitPatient({
        full_name: form.full_name.trim(),
        date_of_birth: form.date_of_birth,
        sex: form.sex,
        weight_kg: form.weight_kg ? Number(form.weight_kg) : null,
        ward_id: options.ward.id,
        bed_id: form.bed_id,
        admission_reason: form.admission_reason.trim() || null,
        attending_doctor_id: user.id,
      })
      if (form.nurse_id) await assignNurse(patient.id, form.nurse_id)
      onAdmitted(patient)
    } catch (err) {
      setErrors(errorFields(err))
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="dialog" aria-modal="true">
      <form onSubmit={submit} className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl" noValidate>
        <h2 className="font-display text-xl font-semibold text-ink">Admit patient</h2>
        <p className="text-sm text-muted">{options ? `To ${options.ward.name}` : 'Loading ward…'}</p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Row label="Full name" error={errors.full_name}>
              <input className={input} value={form.full_name} onChange={set('full_name')} />
            </Row>
          </div>
          <Row label="Date of birth" error={errors.date_of_birth}>
            <input type="date" className={input} value={form.date_of_birth} onChange={set('date_of_birth')} />
          </Row>
          <Row label="Sex" error={errors.sex}>
            <select className={input} value={form.sex} onChange={set('sex')}>
              <option value="">Choose…</option>
              {options?.sexes.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </Row>
          <Row label="Bed" error={errors.bed_id}>
            <select className={input} value={form.bed_id} onChange={set('bed_id')}>
              <option value="">Choose a free bed…</option>
              {options?.beds.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.label}
                  {b.is_icu ? ' (ICU)' : ''}
                </option>
              ))}
            </select>
          </Row>
          <Row label="Responsible nurse" error={errors.nurse_id}>
            <select className={input} value={form.nurse_id} onChange={set('nurse_id')}>
              <option value="">Assign later</option>
              {options?.nurses.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.full_name}
                </option>
              ))}
            </select>
          </Row>
          <Row label="Weight (kg, optional)" error={errors.weight_kg}>
            <input type="number" className={input} value={form.weight_kg} onChange={set('weight_kg')} />
          </Row>
          <div className="sm:col-span-2">
            <Row label="Reason for admission" error={errors.admission_reason}>
              <input className={input} value={form.admission_reason} onChange={set('admission_reason')} />
            </Row>
          </div>
        </div>

        {formError && <p className="mt-4 text-sm text-danger">{formError}</p>}
        <div className="mt-6 flex justify-end gap-2">
          <Btn variant="secondary" onClick={onClose}>
            Cancel
          </Btn>
          <Btn type="submit" loading={saving}>
            Admit
          </Btn>
        </div>
      </form>
    </div>
  )
}
