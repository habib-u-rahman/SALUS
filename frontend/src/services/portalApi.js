// Portal API boundary for real and mock Module 7 data. Belongs to: Module 7 Patient Portal.

import api from './api.js'
import * as mock from './portalMock.js'

const MOCK = import.meta.env.VITE_MOCK_PORTAL !== 'false'

function patientPath(patientId, suffix) {
  return patientId ? `/portal/patients/${patientId}${suffix}` : `/portal${suffix}`
}

export function portalErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (error?.isMock) return error.message
  const message = error?.response?.data?.error?.message
  if (typeof message === 'string') return message
  if (!error?.response) return 'Cannot reach the server. Please check your connection.'
  return fallback
}

export async function getPortalHome(patientId) {
  if (MOCK) return mock.mockGetHome(patientId)
  const { data } = await api.get(patientPath(patientId, '/home'))
  return data
}

export async function listPortalMedicines({ patientId, q, status = 'active' } = {}) {
  if (MOCK) return mock.mockListMedicines(q)
  const { data } = await api.get(patientPath(patientId, '/medicines'), { params: { q, status } })
  return data
}

export async function getPortalMedicine(id) {
  if (MOCK) return mock.mockGetMedicine(id)
  const { data } = await api.get(`/portal/medicines/${id}`)
  return data
}

export async function addPortalMedicine(payload, patientId) {
  if (MOCK) return mock.mockAddMedicine(payload)
  const { data } = await api.post(patientPath(patientId, '/medicines'), payload)
  return data
}

export async function updatePortalMedicine(id, payload) {
  if (MOCK) return mock.mockUpdateMedicine(id, payload)
  const { data } = await api.patch(`/portal/medicines/${id}`, payload)
  return data
}

export async function stopPortalMedicine(id, payload = {}) {
  if (MOCK) return mock.mockStopMedicine(id, payload)
  const { data } = await api.post(`/portal/medicines/${id}/stop`, payload)
  return data
}

export async function searchPortalMedicines(q) {
  if (MOCK) return mock.mockSearchMedicines(q)
  const { data } = await api.get('/portal/medicine-search', { params: { q } })
  return data
}

export async function getPortalPrescribers(patientId) {
  if (MOCK) return mock.mockGetPrescribers()
  const { data } = await api.get(patientPath(patientId, '/prescribers'))
  return data
}

export async function getPortalOptions() {
  if (MOCK) return mock.mockGetOptions()
  const { data } = await api.get('/portal/options')
  return data
}

export async function uploadPortalMedicineScan({ kind, file }, patientId) {
  if (MOCK) return mock.mockUploadScan(kind, file)
  const form = new FormData()
  form.append('kind', kind)
  form.append('file', file)
  const { data } = await api.post(patientPath(patientId, '/medicine-scans'), form)
  return data
}

export async function getPortalMedicineScan(id) {
  if (MOCK) return mock.mockGetScan(id)
  const { data } = await api.get(`/portal/medicine-scans/${id}`)
  return data
}

export async function getPortalMedicineScanImage(id) {
  if (MOCK) return mock.mockGetScanImage(id)
  const { data } = await api.get(`/portal/medicine-scans/${id}/image`, { responseType: 'blob' })
  return data
}

export async function discardPortalMedicineScan(id) {
  if (MOCK) return mock.mockDiscardScan(id)
  const { data } = await api.post(`/portal/medicine-scans/${id}/discard`)
  return data
}

export async function listPortalWarnings(patientId, status = 'open') {
  if (MOCK) return mock.mockListWarnings()
  const { data } = await api.get(patientPath(patientId, '/warnings'), { params: { status } })
  return data
}

export async function getPortalWarning(id) {
  if (MOCK) return mock.mockGetWarning(id)
  const { data } = await api.get(`/portal/warnings/${id}`)
  return data
}

export async function acknowledgePortalWarning(id) {
  if (MOCK) return mock.mockAcknowledgeWarning(id)
  const { data } = await api.post(`/portal/warnings/${id}/acknowledge`)
  return data
}

export async function listPortalReminders(patientId) {
  if (MOCK) return mock.mockListReminders()
  const { data } = await api.get(patientPath(patientId, '/reminders'))
  return data
}

export async function createPortalReminder(payload) {
  if (MOCK) return mock.mockCreateReminder(payload)
  const { data } = await api.post('/portal/reminders', payload)
  return data
}

export async function updatePortalReminder(id, payload) {
  if (MOCK) return mock.mockUpdateReminder(id, payload)
  const { data } = await api.patch(`/portal/reminders/${id}`, payload)
  return data
}

export async function deletePortalReminder(id) {
  if (MOCK) return mock.mockDeleteReminder(id)
  await api.delete(`/portal/reminders/${id}`)
}

export async function getPortalDosesToday(patientId) {
  if (MOCK) return mock.mockGetDosesToday()
  const { data } = await api.get(patientPath(patientId, '/doses/today'))
  return data
}

export async function markPortalDoseTaken(id) {
  if (MOCK) return mock.mockMarkDoseTaken(id)
  const { data } = await api.post(`/portal/doses/${id}/taken`)
  return data
}

export async function skipPortalDose(id) {
  if (MOCK) return mock.mockSkipDose(id)
  const { data } = await api.post(`/portal/doses/${id}/skip`)
  return data
}

export async function getPortalDoseHistory({ patientId, from, to, medicationId } = {}) {
  if (MOCK) return mock.mockGetDoseHistory()
  const { data } = await api.get(patientPath(patientId, '/doses/history'), { params: { from, to, medication_id: medicationId } })
  return data
}

export async function logPortalDose(payload, patientId) {
  if (MOCK) return mock.mockLogDose(payload)
  const { data } = await api.post(patientPath(patientId, '/doses/log'), payload)
  return data
}

export async function getPortalAdherenceWeek(patientId) {
  if (MOCK) return mock.mockGetAdherenceWeek()
  const { data } = await api.get(patientPath(patientId, '/adherence/week'))
  return data
}

export async function getPortalFamily() {
  if (MOCK) return mock.mockGetFamily()
  const { data } = await api.get('/portal/family')
  return data
}

export async function sendPortalFamilyInvite(payload) {
  if (MOCK) return mock.mockSendFamilyInvite(payload)
  const { data } = await api.post('/portal/family/invites', payload)
  return data
}

export async function addPortalDependent(payload) {
  if (MOCK) return mock.mockAddDependent(payload)
  const { data } = await api.post('/portal/family/dependents', payload)
  return data
}

export async function removePortalFamilyLink(id) {
  if (MOCK) return mock.mockRemoveFamilyLink(id)
  const { data } = await api.delete(`/portal/family/links/${id}`)
  return data
}

export async function getPortalNotifications() {
  if (MOCK) return mock.mockGetNotifications()
  const { data } = await api.get('/portal/notifications')
  return data
}

// TODO: Replace this mock assistant with the future Ask SALUS backend endpoint.
export async function askSalus(question) {
  await new Promise((resolve) => setTimeout(resolve, 600))
  const text = String(question || '').toLowerCase()
  if (text.includes('glucophage') || text.includes('food')) {
    return 'Yes. Glucophage (metformin) is best taken with meals or just after eating. This helps prevent an upset stomach. Keep taking it the way Dr. Imran Qureshi prescribed: 500 mg twice a day.'
  }
  if (text.includes('risek')) {
    return 'Risek is usually taken before breakfast. If you miss a dose, take it when you remember unless it is close to the next dose. Ask your doctor or pharmacist if you are unsure.'
  }
  if (text.includes('panadol') || text.includes('headache')) {
    return 'Panadol (paracetamol) does not interact with any of your current medicines. Do not take more than 8 tablets of 500 mg in 24 hours. If the headache lasts more than 3 days, see your doctor.'
  }
  return 'I can only answer from your medicine list and official drug labels. Please ask a more specific question or speak with your doctor about your symptoms.'
}
