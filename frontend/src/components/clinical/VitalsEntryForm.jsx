// Bedside entry of vital signs and lab results by a nurse or doctor, saved
// through Module 1 (POST /patients/{id}/readings and /labs): validated,
// stored as FHIR Observations, NEWS2 worked out when all seven parameters
// are entered, and then scored for sepsis risk by Module 2.
// Belongs to: Module 1 Data Intake (frontend side).

import { useState } from 'react'
import { Btn } from '../ui/Card.jsx'
import { saveLabs, saveReadings } from '../../services/clinicalApi.js'
import { errorFields, errorMessage } from '../../services/authApi.js'

const VITALS = [
  ['heart_rate', 'Heart rate', '/min', '1'],
  ['respiratory_rate', 'Respiratory rate', '/min', '1'],
  ['systolic_bp', 'Systolic BP', 'mmHg', '1'],
  ['diastolic_bp', 'Diastolic BP', 'mmHg', '1'],
  ['temperature', 'Temperature', '°C', '0.1'],
  ['spo2', 'SpO₂', '%', '1'],
]
// [key, label, display unit, step, UCUM unit Module 1 expects]
const LABS = [
  ['lactate', 'Lactate', 'mmol/L', '0.1', 'mmol/L'],
  ['wbc', 'White cells', '×10³/µL', '0.1', '10*3/uL'],
  ['creatinine', 'Creatinine', 'mg/dL', '0.01', 'mg/dL'],
  ['egfr', 'eGFR', 'mL/min', '1', 'mL/min/{1.73_m2}'],
  ['platelets', 'Platelets', '×10³/µL', '1', '10*3/uL'],
  ['bilirubin_total', 'Bilirubin', 'mg/dL', '0.1', 'mg/dL'],
]
const CONSCIOUSNESS = [
  ['', 'Not assessed'],
  ['alert', 'Alert'],
  ['confused', 'New confusion'],
  ['voice', 'Responds to voice'],
  ['pain', 'Responds to pain'],
  ['unresponsive', 'Unresponsive'],
]

const inputClass = (error) =>
  `h-10 w-full rounded-lg border bg-white px-3 text-sm outline-none focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15 ${error ? 'border-danger' : 'border-line'}`

function Field({ name, label, unit, step, value, error, onChange }) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-muted">{label}</span>
      <div className="relative mt-1">
        <input type="number" inputMode="decimal" step={step} value={value} onChange={(e) => onChange(name, e.target.value)}
          className={`${inputClass(error)} pr-16`} />
        <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-muted">{unit}</span>
      </div>
      {error && <span className="mt-1 block text-xs text-danger">{error}</span>}
    </label>
  )
}

export default function VitalsEntryForm({ patientId, onSaved }) {
  const [values, setValues] = useState({})
  const [consciousness, setConsciousness] = useState('')
  const [oxygen, setOxygen] = useState(false)
  const [showLabs, setShowLabs] = useState(false)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState('')
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (name, v) => setValues((s) => ({ ...s, [name]: v }))
  const num = (k) => (values[k] === '' || values[k] == null ? undefined : Number(values[k]))

  async function onSubmit(e) {
    e.preventDefault()
    setErrors({})
    setFormError('')
    setMessage('')

    const vitals = {}
    for (const [k] of VITALS) if (num(k) !== undefined) vitals[k] = num(k)
    if (consciousness) vitals.consciousness = consciousness
    const labs = LABS.filter(([k]) => num(k) !== undefined).map(([k, , , , unit]) => ({ name: k, value: num(k), unit }))

    if ((vitals.systolic_bp === undefined) !== (vitals.diastolic_bp === undefined)) {
      setErrors({ systolic_bp: 'Enter both blood pressure numbers.', diastolic_bp: 'Enter both blood pressure numbers.' })
      return
    }
    if (!Object.keys(vitals).length && !labs.length) {
      setFormError('Enter at least one reading.')
      return
    }

    setSaving(true)
    try {
      const parts = []
      if (Object.keys(vitals).length) {
        const saved = await saveReadings(patientId, { ...vitals, supplemental_oxygen: oxygen, temperature_unit: 'C' })
        parts.push(`${saved.observations.length} reading${saved.observations.length === 1 ? '' : 's'} saved`)
        if (saved.news2) parts.push(`NEWS2 ${saved.news2.total} (${saved.news2.risk_band})`)
      }
      if (labs.length) {
        const saved = await saveLabs(patientId, labs)
        parts.push(`${saved.length} lab result${saved.length === 1 ? '' : 's'} saved`)
      }
      setValues({})
      setConsciousness('')
      setOxygen(false)
      setMessage(`${parts.join(' · ')}. The sepsis risk is being updated.`)
      onSaved?.()
    } catch (err) {
      setErrors(errorFields(err))
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4" noValidate>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {VITALS.map(([name, label, unit, step]) => (
          <Field key={name} name={name} label={label} unit={unit} step={step} value={values[name] ?? ''} error={errors[name]} onChange={set} />
        ))}
        <label className="block">
          <span className="text-xs font-medium text-muted">Alert and awake?</span>
          <select value={consciousness} onChange={(e) => setConsciousness(e.target.value)} className={`${inputClass(errors.consciousness)} mt-1`}>
            {CONSCIOUSNESS.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 self-end pb-2 text-sm text-ink">
          <input type="checkbox" checked={oxygen} onChange={(e) => setOxygen(e.target.checked)} />
          On supplemental oxygen
        </label>
      </div>
      <div>
        <button type="button" className="text-sm font-semibold text-brand-700 hover:underline" onClick={() => setShowLabs((s) => !s)}>
          {showLabs ? 'Hide lab results' : 'Add lab results'}
        </button>
      </div>
      {showLabs && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {LABS.map(([name, label, unit, step]) => (
            <Field key={name} name={name} label={label} unit={unit} step={step} value={values[name] ?? ''} error={errors[name]} onChange={set} />
          ))}
        </div>
      )}
      {formError && <p className="text-sm text-danger">{formError}</p>}
      {message && <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{message}</p>}
      <div>
        <Btn type="submit" loading={saving}>
          Save readings
        </Btn>
      </div>
    </form>
  )
}
