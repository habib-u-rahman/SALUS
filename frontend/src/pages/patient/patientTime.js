// Shared patient time formatting in Pakistan time. Belongs to: Module 7 Patient Portal.

export const PATIENT_TIMEZONE = 'Asia/Karachi'

export function formatPatientClock(value) {
  if (!value) return ''
  const [hoursText, minutesText = '00'] = String(value).split(':')
  const hours = Number(hoursText)
  if (!Number.isFinite(hours)) return String(value)
  const period = hours >= 12 ? 'PM' : 'AM'
  const displayHour = hours % 12 || 12
  return `${displayHour}:${String(minutesText).padStart(2, '0')} ${period}`
}

export function formatPatientDateTime(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: PATIENT_TIMEZONE,
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }).formatToParts(date)
  const get = (type) => parts.find((part) => part.type === type)?.value || ''
  return `${get('weekday')} ${get('day')} ${get('month')} · ${get('hour')}:${get('minute')} ${get('dayPeriod')}`
}

export function formatPatientCheckedTime(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-US', {
    timeZone: PATIENT_TIMEZONE,
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}
