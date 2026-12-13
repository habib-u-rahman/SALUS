// API calls for the clinical and admin screens. Each function returns the
// response body; errors are axios errors (see authApi.errorMessage).
// Belongs to: Module 1 Data Intake, Module 2 Sepsis Prediction,
// Module 8 Doctor & Nurse Dashboard, Module 10 Admin Panel (frontend side).

import api from './api.js'

const get = (url, params) => api.get(url, { params }).then((r) => r.data)
const post = (url, body) => api.post(url, body).then((r) => r.data)
const put = (url, body) => api.put(url, body).then((r) => r.data)
const patch = (url, body) => api.patch(url, body).then((r) => r.data)
const del = (url) => api.delete(url).then((r) => r.data)

// ---- Dashboard (Module 8) ----
export const listPatients = (params = {}) => get('/dashboard/patients', params)
export const getPatient = (id) => get(`/dashboard/patients/${id}`)
export const getMyRecord = () => get('/dashboard/me')
export const getAdmissionOptions = () => get('/dashboard/admission-options')
export const listWardNurses = () => get('/dashboard/nurses')
export const assignNurse = (id, nurseId) => put(`/dashboard/patients/${id}/nurse`, { nurse_id: nurseId })
export const getRiskHistory = (id, hours = 12) => get(`/dashboard/patients/${id}/risk-history`, { hours })
export const getEarlyWarning = (id) => get(`/dashboard/patients/${id}/early-warning`)
export const getTimeline = (id) => get(`/dashboard/patients/${id}/timeline`)
export const exportFhir = (id) => get(`/dashboard/patients/${id}/fhir`)
export const getGeneratorTargets = () => get('/dashboard/generator-targets')

// ---- Admission / discharge (Module 8, routes/patients.py) ----
export const admitPatient = (body) => post('/patients', body)
export const dischargePatient = (id) => post(`/patients/${id}/discharge`)

// ---- Readings (Module 1) ----
export const checkReadings = (id, body) => post(`/patients/${id}/readings/check`, body)
export const saveReadings = (id, body) => post(`/patients/${id}/readings`, body)
export const saveLabs = (id, results) => post(`/patients/${id}/labs`, { results })
export const getVitalSeries = (id, names, hours = 12) =>
  get(`/patients/${id}/vitals-series`, { names: names.join(','), hours })

// ---- Demo generator (Module 1) ----
export const listScenarios = () => get('/generator/scenarios')
export const listGeneratorRuns = () => get('/generator/runs')
export const startGeneratorRun = (body) => post('/generator/runs', body)
export const stopGeneratorRun = (runId) => post(`/generator/runs/${runId}/stop`)

// ---- Risk (Module 2) ----
export const getModelInfo = () => get('/predictions/model')
export const getLatestPrediction = (id) => get(`/predictions/patients/${id}/latest`)
export const rescorePatient = (id) => post(`/predictions/patients/${id}/rescore`)

// ---- Alerts (Module 8) ----
export const listAlerts = (params = {}) => get('/alerts', params)
export const getAlert = (id) => get(`/alerts/${id}`)
export const acknowledgeAlert = (id) => post(`/alerts/${id}/acknowledge`)
export const escalateAlert = (id, note) => post(`/alerts/${id}/escalate`, { note })
export const resolveAlert = (id, note) => post(`/alerts/${id}/resolve`, { note })

// ---- Admin (Module 10) ----
export const getAdminOverview = (hours = 24) => get('/admin/overview', { hours })
export const getSettings = () => get('/admin/settings')
export const updateSetting = (key, value) => put(`/admin/settings/${key}`, { value })
export const getAuditLogs = (params) => get('/admin/audit-logs', params)
export const listUsers = (params) => get('/admin/users', params)
export const updateUser = (id, body) => patch(`/admin/users/${id}`, body)
export const deleteUser = (id) => del(`/admin/users/${id}`)
export const listAccountRequests = (params) => get('/admin/account-requests', params)
export const getAccountRequest = (id) => get(`/admin/account-requests/${id}`)
export const getRecentDecisions = () => get('/admin/account-requests/recent-decisions')
export const approveAccountRequest = (id, body = {}) => post(`/admin/account-requests/${id}/approve`, body)
export const rejectAccountRequest = (id, body) => post(`/admin/account-requests/${id}/reject`, body)
export const requestAccountInfo = (id, message) => post(`/admin/account-requests/${id}/request-info`, { message })
