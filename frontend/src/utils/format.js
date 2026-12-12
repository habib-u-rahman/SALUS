// Formatting helpers shared by the dashboards: times, percentages, and the
// risk level (colour band) for a sepsis risk score.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

const timeFmt = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit' })
const dateTimeFmt = new Intl.DateTimeFormat('en-GB', {
  day: '2-digit',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

export const fmtTime = (iso) => (iso ? timeFmt.format(new Date(iso)) : '—')
export const fmtDateTime = (iso) => (iso ? dateTimeFmt.format(new Date(iso)) : '—')
// A risk that rounds to 100% is shown as ">99%": no model is ever certain.
export const pct = (v, digits = 0) => {
  if (v == null) return '—'
  if (digits === 0 && v >= 0.995) return '>99%'
  return `${(v * 100).toFixed(digits)}%`
}

export function fmtAgo(iso) {
  if (!iso) return '—'
  const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 45) return 'just now'
  const minutes = Math.round(seconds / 60)
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  return fmtDateTime(iso)
}

export function fmtHours(h) {
  if (h == null) return '—'
  const total = Math.round(Math.abs(h) * 60)
  const hours = Math.floor(total / 60)
  const minutes = total % 60
  return hours ? `${hours} h ${minutes ? `${minutes} min` : ''}`.trim() : `${minutes} min`
}

// Risk bands used for colour across every screen.
export function riskLevel(score, threshold = 0.75) {
  if (score == null) return 'none'
  if (score >= 0.9) return 'critical'
  if (score >= threshold) return 'high'
  if (score >= 0.3) return 'moderate'
  return 'low'
}

export const RISK_STYLES = {
  none: { label: 'No data', chip: 'bg-slate-100 text-slate-600', bar: 'bg-slate-300', text: 'text-slate-500' },
  low: { label: 'Low', chip: 'bg-emerald-50 text-emerald-700', bar: 'bg-emerald-500', text: 'text-emerald-700' },
  moderate: { label: 'Moderate', chip: 'bg-amber-50 text-amber-700', bar: 'bg-amber-500', text: 'text-amber-700' },
  high: { label: 'High', chip: 'bg-orange-50 text-orange-700', bar: 'bg-orange-500', text: 'text-orange-700' },
  critical: { label: 'Critical', chip: 'bg-red-50 text-red-700', bar: 'bg-red-600', text: 'text-red-700' },
}

export const VITAL_ORDER = ['heart_rate', 'respiratory_rate', 'systolic_bp', 'diastolic_bp', 'temperature', 'spo2']
export const LAB_ORDER = ['lactate', 'wbc', 'creatinine', 'egfr', 'platelets', 'bilirubin_total']

export const VITAL_LABELS = {
  heart_rate: 'Heart rate',
  respiratory_rate: 'Resp. rate',
  systolic_bp: 'Systolic BP',
  diastolic_bp: 'Diastolic BP',
  temperature: 'Temp',
  spo2: 'SpO₂',
  consciousness: 'Consciousness',
  lactate: 'Lactate',
  wbc: 'WBC',
  creatinine: 'Creatinine',
  egfr: 'eGFR',
  platelets: 'Platelets',
  bilirubin_total: 'Bilirubin',
}

export const UNITS = {
  heart_rate: '/min',
  respiratory_rate: '/min',
  systolic_bp: 'mmHg',
  diastolic_bp: 'mmHg',
  temperature: '°C',
  spo2: '%',
  lactate: 'mmol/L',
  wbc: '×10³/µL',
  creatinine: 'mg/dL',
  egfr: 'mL/min',
  platelets: '×10³/µL',
  bilirubin_total: 'mg/dL',
}

// Usual adult range (same as Module 1's catalogue), to shade charts and
// colour a value that is out of range.
export const NORMAL = {
  heart_rate: [60, 100],
  respiratory_rate: [12, 20],
  systolic_bp: [100, 140],
  diastolic_bp: [60, 90],
  temperature: [36.1, 37.5],
  spo2: [95, 100],
  lactate: [0.5, 2.2],
  wbc: [4, 11],
  creatinine: [0.6, 1.3],
  egfr: [90, 130],
  platelets: [150, 450],
  bilirubin_total: [0.1, 1.2],
}

export function isAbnormal(kind, value) {
  const range = NORMAL[kind]
  return range && value != null ? value < range[0] || value > range[1] : false
}

// A latest reading from the dashboard API: {value, text, unit, flags}.
// Module 1 flags a value outside the normal range when it saves it.
export function readingIsAbnormal(kind, reading) {
  if (!reading) return false
  if (kind === 'consciousness') return reading.text && reading.text !== 'alert'
  return (reading.flags?.length ?? 0) > 0 || isAbnormal(kind, reading.value)
}

export function fmtValue(kind, value) {
  if (value == null) return '—'
  return ['temperature', 'lactate', 'creatinine', 'bilirubin_total', 'wbc'].includes(kind)
    ? Number(value).toFixed(1)
    : Math.round(value)
}

export function fmtReading(kind, reading) {
  if (!reading) return '—'
  if (kind === 'consciousness') return reading.text ?? '—'
  return fmtValue(kind, reading.value)
}

export const ROLE_LABEL = { doctor: 'Doctor', nurse: 'Nurse', patient: 'Patient', admin: 'Administrator' }

// Colours for an alert's status badge.
export const STATUS_STYLE = {
  new: 'bg-red-100 text-red-800',
  acknowledged: 'bg-blue-100 text-blue-800',
  escalated: 'bg-amber-100 text-amber-800',
  resolved: 'bg-emerald-100 text-emerald-800',
}

// Readable names for audit log actions.
export const ACTION_LABEL = {
  'auth.login_success': 'Signed in',
  'auth.login_failed': 'Failed sign-in',
  'auth.account_locked': 'Account locked after failed sign-ins',
  'auth.register': 'Registered',
  'auth.email_verified': 'Email verified',
  'auth.password_reset': 'Password reset',
  'auth.refresh_token_reuse_detected': 'Stolen session blocked',
  'admin.account_approved': 'Staff account approved',
  'admin.account_rejected': 'Staff account rejected',
  'admin.account_needs_info': 'More information requested',
  'admin.account_request_updated': 'Account request edited',
  'admin.user_updated': 'User updated',
  'alert.raised': 'Alert raised',
  'alert.acknowledged': 'Alert acknowledged',
  'alert.escalated': 'Alert escalated',
  'alert.resolved': 'Alert resolved',
  'observation.recorded': 'Readings entered',
  'setting.updated': 'Setting changed',
  'patient.admitted': 'Patient admitted',
  'patient.discharged': 'Patient discharged',
  'patient.nurse_assigned': 'Nurse assigned',
  'patient.fhir_exported': 'FHIR record exported',
  'allergy.recorded': 'Allergy recorded',
  'allergy.updated': 'Allergy updated',
  'observation.entered_in_error': 'Reading marked as entered in error',
  'medicine.added': 'Medicine added',
  'medicine.changed': 'Medicine changed',
  'medicine.stopped': 'Medicine stopped',
  'warning.acknowledged': 'Medicine warning acknowledged',
  'family.invite_sent': 'Family invite sent',
  'family.invite_accepted': 'Family invite accepted',
  'family.invite_declined': 'Family invite declined',
  'family.link_removed': 'Family link removed',
  'family.dependent_added': 'Dependent added',
}
