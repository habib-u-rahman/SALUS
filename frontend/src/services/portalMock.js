// Mock portal fixtures and in-memory mutations. Belongs to: Module 7 Patient Portal.

const wait = (ms = 350) => new Promise((resolve) => setTimeout(resolve, ms + Math.round(Math.random() * 220)))

const clone = (value) => JSON.parse(JSON.stringify(value))

const state = {
  home: {
    full_name: 'Ayesha Khalid', greeting: 'Good morning', date: '2026-10-14',
    open_warnings_count: 1, top_warning_title: 'Brufen and Disprin may not be safe together',
    today_doses: [
      { scheduled_dose_id: 'dose-1', time: '08:00', medicine_name: 'Risek 20 mg', dose_text: '1 capsule', timing_note: 'before breakfast', status: 'taken' },
      { scheduled_dose_id: 'dose-2', time: '08:30', medicine_name: 'Glucophage 500 mg', dose_text: '1 tablet', timing_note: 'with breakfast', status: 'taken' },
      { scheduled_dose_id: 'dose-3', time: '09:00', medicine_name: 'Concor 5 mg', dose_text: '1 tablet', timing_note: 'morning', status: 'taken' },
      { scheduled_dose_id: 'dose-4', time: '14:00', medicine_name: 'Disprin 75 mg', dose_text: '1 tablet', timing_note: 'after lunch', status: 'due' },
      { scheduled_dose_id: 'dose-5', time: '20:30', medicine_name: 'Glucophage 500 mg', dose_text: '1 tablet', timing_note: 'with dinner', status: 'upcoming' },
    ],
    today_taken: 3, today_total: 5, medicines_total: 5,
    prescriber_groups: [
      { label: 'Dr. Imran Qureshi · Diabetes clinic', count: 2 },
      { label: 'Dr. Sana Malik · Cardiology', count: 2 },
      { label: 'Added by me', count: 1 },
    ], unread_notifications: 2,
  },
  medicines: [
    { id: 'med-1', brand_name: 'Glucophage', display_name: 'Metformin 500 mg tablet', dose_text: '500 mg', how_often: 'Twice daily, with meals', prescribed_by: 'Dr. Imran Qureshi', safety: 'no_issues', status: 'active' },
    { id: 'med-2', brand_name: 'Risek', display_name: 'Omeprazole 20 mg capsule', dose_text: '20 mg', how_often: 'Once daily, before breakfast', prescribed_by: 'Dr. Imran Qureshi', safety: 'no_issues', status: 'active' },
    { id: 'med-3', brand_name: 'Concor', display_name: 'Bisoprolol 5 mg tablet', dose_text: '5 mg', how_often: 'Once daily, morning', prescribed_by: 'Dr. Sana Malik', safety: 'no_issues', status: 'active' },
    { id: 'med-4', brand_name: 'Disprin', display_name: 'Aspirin 75 mg tablet', dose_text: '75 mg', how_often: 'Once daily, after lunch', prescribed_by: 'Dr. Sana Malik', safety: 'check_with_doctor', status: 'active' },
    { id: 'med-5', brand_name: 'Brufen', display_name: 'Ibuprofen 400 mg tablet', dose_text: '400 mg', how_often: 'When needed for pain', prescribed_by: 'Added by me', safety: 'check_with_doctor', status: 'active' },
  ],
  warnings: [{
    id: 'warning-1', patient_id: 'patient-1', kind: 'drug_interaction', severity: 'high',
    title: 'Brufen and Disprin may not be safe together',
    what_it_means: 'Taking ibuprofen with aspirin can raise the chance of bleeding in your stomach. Ibuprofen can also stop low-dose aspirin from protecting your heart as well as it should.',
    what_you_can_do: [
      'Do not stop Disprin on your own. Your heart doctor prescribed it.',
      'Ask your doctor or pharmacist about a safer pain medicine, such as paracetamol (Panadol).',
      'Get help quickly if you notice black stools, vomiting blood or severe stomach pain.',
    ], get_help_if: 'Seek urgent care for black stools, vomiting blood, or severe stomach pain.',
    sources: [
      { label: 'Ibuprofen tablets label', url: 'https://www.drugs.com/ibuprofen.html' },
      { label: 'Aspirin label', url: 'https://www.drugs.com/aspirin.html' },
      { label: 'Interaction check', url: 'https://www.drugs.com/drug_interactions.html' },
    ],
    status: 'open', checked_at: '2026-10-14T10:43:00+05:00', acknowledged_at: null,
    medicine_a: { id: 'med-5', brand_name: 'Brufen', added_by: 'Added by me' },
    medicine_b: { id: 'med-4', brand_name: 'Disprin', added_by: 'Dr. Sana Malik' },
  }],
  reminders: [
    { id: 'reminder-1', medication_id: 'med-1', medicine_name: 'Glucophage 500 mg', times: ['08:30', '20:30'], days_of_week: [1,2,3,4,5,6,7], timing_note: 'with meals', active: true, is_prn: false },
    { id: 'reminder-2', medication_id: 'med-2', medicine_name: 'Risek 20 mg', times: ['08:00'], days_of_week: [1,2,3,4,5,6,7], timing_note: 'before breakfast', active: true, is_prn: false },
    { id: 'reminder-3', medication_id: 'med-3', medicine_name: 'Concor 5 mg', times: ['09:00'], days_of_week: [1,2,3,4,5,6,7], timing_note: null, active: true, is_prn: false },
    { id: 'reminder-4', medication_id: 'med-4', medicine_name: 'Disprin 75 mg', times: ['14:00'], days_of_week: [1,2,3,4,5,6,7], timing_note: 'after lunch', active: true, is_prn: false },
    { id: null, medication_id: 'med-5', medicine_name: 'Brufen 400 mg', times: [], days_of_week: [], timing_note: 'when needed', active: false, is_prn: true },
  ],
  doses: [
    { id: 'dose-1', medication_id: 'med-2', medicine_name: 'Risek 20 mg', due_at: '2026-10-14T08:00:00+05:00', status: 'taken', responded_at: '2026-10-14T08:02:00+05:00' },
    { id: 'dose-2', medication_id: 'med-1', medicine_name: 'Glucophage 500 mg', due_at: '2026-10-14T08:30:00+05:00', status: 'taken', responded_at: '2026-10-14T08:31:00+05:00' },
    { id: 'dose-3', medication_id: 'med-3', medicine_name: 'Concor 5 mg', due_at: '2026-10-14T09:00:00+05:00', status: 'taken', responded_at: '2026-10-14T09:03:00+05:00' },
    { id: 'dose-4', medication_id: 'med-4', medicine_name: 'Disprin 75 mg', due_at: '2026-10-14T14:00:00+05:00', status: 'due', responded_at: null },
    { id: 'dose-5', medication_id: 'med-1', medicine_name: 'Glucophage 500 mg', due_at: '2026-10-14T20:30:00+05:00', status: 'upcoming', responded_at: null },
  ],
  adherence: {
    percent: 91, taken: 30, total: 33,
    days: [
      { date: '2026-10-08', label: 'Thu', had_missed: false, in_progress: false },
      { date: '2026-10-09', label: 'Fri', had_missed: true, in_progress: false },
      { date: '2026-10-10', label: 'Sat', had_missed: true, in_progress: false },
      { date: '2026-10-11', label: 'Sun', had_missed: false, in_progress: false },
      { date: '2026-10-12', label: 'Mon', had_missed: true, in_progress: false },
      { date: '2026-10-13', label: 'Tue', had_missed: false, in_progress: false },
      { date: '2026-10-14', label: 'Today', had_missed: false, in_progress: true },
    ],
    missed_doses: [
      { id: 'miss-1', medication_id: 'med-1', medicine_name: 'Glucophage 500 mg', due_at: '2026-10-12T20:30:00+05:00', status: 'missed', responded_at: null },
      { id: 'miss-2', medication_id: 'med-1', medicine_name: 'Glucophage 500 mg', due_at: '2026-10-10T20:30:00+05:00', status: 'missed', responded_at: null },
      { id: 'miss-3', medication_id: 'med-4', medicine_name: 'Disprin 75 mg', due_at: '2026-10-09T14:00:00+05:00', status: 'missed', responded_at: null },
    ],
  },
  family: {
    cared_for: [
      { patient_id: 'rashid-1', link_id: 'link-1', full_name: 'Rashid Khan', relationship: 'Father', age_years: 74, next_dose_text: 'Norvasc 5 mg at 9:00 PM', open_warnings_count: 1, is_dependent: false },
      { patient_id: 'hira-1', link_id: 'link-2', full_name: 'Hira Khan', relationship: 'Daughter', age_years: 9, next_dose_text: 'Calpol syrup 5 ml at 8:00 PM', open_warnings_count: 0, is_dependent: true },
    ], invites_sent: [], invites_received: [],
  },
}

export async function mockGetHome() { await wait(); return clone(state.home) }
export async function mockListMedicines(q) { await wait(); const query = (q || '').toLowerCase(); return clone(state.medicines.filter((m) => !query || `${m.brand_name} ${m.display_name}`.toLowerCase().includes(query))) }
export async function mockGetMedicine(id) { await wait(); const row = state.medicines.find((m) => m.id === id); if (!row) throw new Error('Medicine not found.'); return clone({ id: row.id, patient_id: 'patient-1', brand_name: row.brand_name, generic_name: row.display_name.split(' ')[0], rxcui: null, strength: row.dose_text, form: 'tablet', dose_text: row.dose_text, frequency: row.how_often, frequency_note: null, timing: 'any', prescriber_type: row.prescribed_by === 'Added by me' ? 'self' : 'salus_doctor', prescriber_user_id: null, prescriber_name: row.prescribed_by, prescriber_clinic: null, start_date: '2026-09-01', end_date: null, status: row.status, stopped_reason: null, source: 'manual', notes: null, current_safety: row.safety, can_edit: true }) }
export async function mockAddMedicine(payload) { await wait(); const medicine = { id: `med-${state.medicines.length + 1}`, brand_name: payload.brand_name, display_name: `${payload.generic_name || payload.brand_name} ${payload.strength || ''} ${payload.form || 'tablet'}`.trim(), dose_text: payload.dose_text, how_often: payload.frequency || 'As prescribed', prescribed_by: payload.prescriber_name || 'Added by me', safety: 'no_issues', status: 'active' }; state.medicines.push(medicine); state.home.medicines_total = state.medicines.length; return mockGetMedicine(medicine.id) }
export async function mockUpdateMedicine(id, payload) { await wait(); const row = state.medicines.find((m) => m.id === id); if (row) Object.assign(row, payload.dose_text ? { dose_text: payload.dose_text } : {}, payload.frequency ? { how_often: payload.frequency } : {}); return mockGetMedicine(id) }
export async function mockStopMedicine(id) { await wait(); const row = state.medicines.find((m) => m.id === id); if (row) row.status = 'stopped'; return mockGetMedicine(id) }
export async function mockSearchMedicines(q) { await wait(180); const query = (q || '').toLowerCase(); return clone([{ brand_name: 'Brufen', generic_name: 'Ibuprofen', strength: '400 mg', form: 'tablet' }, { brand_name: 'Glucophage', generic_name: 'Metformin', strength: '500 mg', form: 'tablet' }].filter((m) => !query || m.brand_name.toLowerCase().includes(query) || m.generic_name.toLowerCase().includes(query))) }
export async function mockGetPrescribers() { await wait(); return clone([{ user_id: 'doctor-1', full_name: 'Dr. Imran Qureshi', clinic: 'Diabetes clinic' }, { user_id: 'doctor-2', full_name: 'Dr. Sana Malik', clinic: 'Cardiology' }]) }
export async function mockGetOptions() { await wait(); return clone({ forms: ['tablet', 'capsule', 'syrup', 'injection'], frequencies: ['Once daily', 'Twice daily', 'Three times daily', 'When needed'], timings: ['any', 'morning', 'before_meals', 'after_meals'], relationships: ['Father', 'Mother', 'Daughter', 'Son', 'Sibling', 'Spouse', 'Other'] }) }
export async function mockUploadScan(kind) { await wait(700); const scan = { id: 'scan-1', patient_id: 'patient-1', kind, status: 'recognized', raw_text: kind === 'prescription' ? 'Brufen 400 mg tablet' : 'Brufen Ibuprofen 400 mg film-coated tablets 10 x 10', candidates: [{ brand: 'Brufen', generic: 'Ibuprofen', strength: '400 mg', form: 'Tablet', frequency: 'When needed for pain', confidence: 0.98 }] }; return clone(scan) }
export async function mockGetScan(id) { await wait(); return clone({ id, patient_id: 'patient-1', kind: 'box_or_strip', status: 'recognized', raw_text: 'Brufen 400 mg', candidates: [{ brand: 'Brufen', generic: 'Ibuprofen', strength: '400 mg', form: 'Tablet', frequency: 'When needed for pain', confidence: 0.98 }] }) }
export async function mockGetScanImage() { await wait(); return null }
export async function mockDiscardScan(id) { await wait(); return clone({ id, patient_id: 'patient-1', kind: 'box_or_strip', status: 'discarded', raw_text: null, candidates: [] }) }
export async function mockListWarnings() { await wait(); return clone(state.warnings) }
export async function mockGetWarning(id) { await wait(); const warning = state.warnings.find((item) => item.id === id); if (!warning) throw new Error('Warning not found.'); return clone(warning) }
export async function mockAcknowledgeWarning(id) { await wait(); const warning = state.warnings.find((item) => item.id === id); if (warning) { warning.status = 'acknowledged'; warning.acknowledged_at = new Date().toISOString(); state.home.open_warnings_count = 0 } return clone(warning) }
export async function mockListReminders() { await wait(); return clone(state.reminders) }
export async function mockCreateReminder(payload) { await wait(); const medicine = state.medicines.find((item) => item.id === payload.medication_id); const row = { id: `reminder-${state.reminders.length + 1}`, medication_id: payload.medication_id, medicine_name: medicine ? `${medicine.brand_name} ${medicine.dose_text}` : 'Medicine', times: payload.times, days_of_week: payload.days_of_week || [1,2,3,4,5,6,7], timing_note: payload.timing_note || null, active: true, is_prn: false }; state.reminders.push(row); return clone(row) }
export async function mockUpdateReminder(id, payload) { await wait(); const row = state.reminders.find((item) => item.id === id); if (row) { state.reminders.forEach((item) => { if (item.medication_id === row.medication_id) Object.assign(item, payload) }) } return clone(row ? state.reminders.find((item) => item.medication_id === row.medication_id) : row) }
export async function mockDeleteReminder(id) { await wait(); state.reminders = state.reminders.filter((item) => item.id !== id); return undefined }
export async function mockGetDosesToday() { await wait(); return clone(state.doses) }
export async function mockMarkDoseTaken(id) { await wait(); const dose = state.doses.find((item) => item.id === id); if (dose) { dose.status = 'taken'; dose.responded_at = new Date().toISOString(); state.home.today_taken = state.doses.filter((item) => item.status === 'taken').length } return clone(dose) }
export async function mockSkipDose(id) { await wait(); const dose = state.doses.find((item) => item.id === id); if (dose) { dose.status = 'missed'; dose.responded_at = new Date().toISOString() } return clone(dose) }
export async function mockGetDoseHistory() { await wait(); return clone(state.doses.filter((dose) => dose.status !== 'upcoming')) }
export async function mockLogDose(payload) { await wait(); const dose = { id: `dose-${state.doses.length + 1}`, medication_id: payload.medication_id, medicine_name: 'Medicine', due_at: payload.taken_at || new Date().toISOString(), status: 'taken', responded_at: payload.taken_at || new Date().toISOString() }; state.doses.push(dose); return clone(dose) }
export async function mockGetAdherenceWeek() { await wait(); return clone(state.adherence) }
export async function mockGetFamily() { await wait(); return clone(state.family) }
export async function mockSendFamilyInvite(payload) { await wait(); state.family.invites_sent.push({ link_id: `invite-${state.family.invites_sent.length + 1}`, contact: payload.contact, relationship: payload.relationship, invited_at: new Date().toISOString() }); return clone({ message: 'If that contact has a SALUS account, an invite has been sent.' }) }
export async function mockAddDependent(payload) { await wait(); const dependent = { patient_id: `dependent-${state.family.cared_for.length + 1}`, link_id: `link-${state.family.cared_for.length + 1}`, full_name: payload.full_name, relationship: payload.relationship, age_years: 9, next_dose_text: null, open_warnings_count: 0, is_dependent: true }; state.family.cared_for.push(dependent); return clone(dependent) }
export async function mockRemoveFamilyLink(id) { await wait(); state.family.cared_for = state.family.cared_for.filter((person) => person.link_id !== id); return clone({ message: 'Family link removed.' }) }
export async function mockGetNotifications() { await wait(); return clone([{ id: 'notification-1', kind: 'warning', title: 'Medicine interaction warning', body: 'Brufen and Disprin may need a review.', data: { warning_id: 'warning-1' }, read_at: null, created_at: '2026-10-14T10:43:00Z' }]) }
// MOCK until m06_assistant_rag is ready.
export async function mockAskSalus(question) { await wait(600); const text = String(question || '').toLowerCase(); if (text.includes('glucophage') || text.includes('food')) return 'Yes. Glucophage (metformin) is best taken with meals or just after eating. This helps prevent an upset stomach. Keep taking it the way Dr. Imran Qureshi prescribed: 500 mg twice a day.'; if (text.includes('risek')) return 'Risek is usually taken before breakfast. If you miss a dose, take it when you remember unless it is close to the next dose. Ask your doctor or pharmacist if you are unsure.'; if (text.includes('panadol') || text.includes('headache')) return 'Panadol (paracetamol) does not interact with any of your current medicines. Do not take more than 8 tablets of 500 mg in 24 hours. If the headache lasts more than 3 days, see your doctor.'; return 'I can only answer from your medicine list and official drug labels. Please ask a more specific question or speak with your doctor about your symptoms.' }
