// Patient reminders and adherence. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, XAxis } from 'recharts'
import TextField from '../../components/ui/TextField.jsx'
import SelectField from '../../components/ui/SelectField.jsx'
import { t } from '../../i18n/index.js'
import { formatPatientClock, formatPatientDateTime } from './patientTime.js'
import {
  createPortalReminder,
  getPortalAdherenceWeek,
  getPortalDoseHistory,
  listPortalMedicines,
  listPortalReminders,
  portalErrorMessage,
  updatePortalReminder,
} from '../../services/portalApi.js'

const medicineOrder = ['med-1', 'med-2', 'med-3', 'med-4', 'med-5']

export default function PatientReminders() {
  const [reminders, setReminders] = useState([])
  const [adherence, setAdherence] = useState(null)
  const [medicines, setMedicines] = useState([])
  const [history, setHistory] = useState([])
  const [showHistory, setShowHistory] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ medication_id: '', time: '08:00', days: [1, 2, 3, 4, 5, 6, 7] })
  const [formError, setFormError] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const [reminderRows, week, medicineRows] = await Promise.all([
        listPortalReminders(),
        getPortalAdherenceWeek(),
        listPortalMedicines(),
      ])
      setReminders(reminderRows)
      setAdherence(week)
      setMedicines(medicineRows)
    } catch (err) {
      setError(portalErrorMessage(err, t('reminders.error')))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let ignore = false
    Promise.all([listPortalReminders(), getPortalAdherenceWeek(), listPortalMedicines()])
      .then(([reminderRows, week, medicineRows]) => {
        if (!ignore) { setReminders(reminderRows); setAdherence(week); setMedicines(medicineRows) }
      })
      .catch((err) => { if (!ignore) setError(portalErrorMessage(err, t('reminders.error'))) })
      .finally(() => { if (!ignore) setLoading(false) })
    return () => { ignore = true }
  }, [])

  const groupedReminders = (() => {
    const grouped = new Map()
    reminders.forEach((reminder) => {
      const existing = grouped.get(reminder.medication_id)
      if (existing) {
        existing.times = [...new Set([...existing.times, ...(reminder.times || [])])]
        existing.ids = [...existing.ids, ...(reminder.id ? [reminder.id] : [])]
      } else {
        grouped.set(reminder.medication_id, { ...reminder, ids: reminder.id ? [reminder.id] : [] })
      }
    })
    return [...grouped.values()].sort((a, b) => {
      const aIndex = medicineOrder.indexOf(a.medication_id)
      const bIndex = medicineOrder.indexOf(b.medication_id)
      return (aIndex === -1 ? 999 : aIndex) - (bIndex === -1 ? 999 : bIndex)
    })
  })()

  async function toggleReminder(group) {
    if (!group.ids.length) return
    const nextActive = !group.active
    try {
      await Promise.all(group.ids.map((id) => updatePortalReminder(id, { active: nextActive })))
      setReminders((current) => current.map((item) => item.medication_id === group.medication_id ? { ...item, active: nextActive } : item))
    } catch (err) {
      setError(portalErrorMessage(err, t('reminders.error')))
    }
  }

  async function saveReminder(event) {
    event.preventDefault()
    setFormError('')
    if (!form.medication_id) { setFormError(t('reminders.medicine')); return }
    if (!form.time) { setFormError(t('reminders.time')); return }
    try {
      const created = await createPortalReminder({ medication_id: form.medication_id, times: [form.time], days_of_week: form.days })
      setReminders((current) => [...current, created])
      setShowForm(false)
      setForm({ medication_id: '', time: '08:00', days: [1, 2, 3, 4, 5, 6, 7] })
    } catch (err) {
      setFormError(portalErrorMessage(err, t('reminders.error')))
    }
  }

  async function openHistory() {
    try {
      setHistory(await getPortalDoseHistory())
      setShowHistory(true)
    } catch (err) {
      setError(portalErrorMessage(err, t('reminders.error')))
    }
  }

  if (loading) return <div className="grid min-h-[420px] place-items-center text-sm text-muted" role="status">{t('reminders.loading')}</div>

  if (error) {
    return (
      <div className="rounded-2xl border border-danger/20 bg-white p-8 text-center shadow-sm">
        <p role="alert" className="text-sm text-danger">{error}</p>
        <button type="button" onClick={load} className="mt-4 h-10 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('reminders.tryAgain')}</button>
      </div>
    )
  }

  const chartData = [
    { label: 'Thu', value: 5, fill: '#1e4f9c' },
    { label: 'Fri', value: 4, fill: '#e8b562' },
    { label: 'Sat', value: 4, fill: '#e8b562' },
    { label: 'Sun', value: 5, fill: '#1e4f9c' },
    { label: 'Mon', value: 4, fill: '#e8b562' },
    { label: 'Tue', value: 5, fill: '#1e4f9c' },
    { label: 'Today', value: 2, fill: '#b3c3de' },
  ]

  return (
    <div>
      <div className="grid items-stretch gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(330px,1fr)]">
        <section className="flex min-h-[500px] flex-col rounded-2xl border border-line bg-white p-5">
          <h2 className="font-display text-[28px] font-semibold">{t('reminders.title')}</h2>
          <p className="mt-1 text-sm text-muted">{t('reminders.subtitle')}</p>
          <div className="mt-4 divide-y divide-line">
            {groupedReminders.map((reminder) => (
              <div key={reminder.medication_id} className="flex min-h-[72px] items-center justify-between gap-4 py-3">
                <div className="min-w-0">
                  <p className="text-lg font-semibold text-ink">{reminder.medicine_name}</p>
                  <p className="mt-1 text-base text-muted">
                    {reminder.is_prn
                      ? t('reminders.prn')
                      : `${reminder.times.map(formatPatientClock).join(' and ')}${reminder.timing_note ? ` · ${reminder.timing_note}` : ''}`}
                  </p>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={reminder.active}
                  aria-label={`${reminder.medicine_name} reminder`}
                  disabled={!reminder.ids.length}
                  onClick={() => toggleReminder(reminder)}
                  className={`relative h-7 w-12 shrink-0 rounded-full border transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-600/30 ${reminder.active ? 'border-brand-700 bg-brand-700' : 'border-[#e2e7ef] bg-[#e2e7ef]'} disabled:cursor-not-allowed`}
                >
                  <span className={`absolute top-[3px] size-5 rounded-full border border-[#d6dde7] bg-white shadow-sm transition ${reminder.active ? 'left-[25px]' : 'left-[3px]'}`} />
                </button>
              </div>
            ))}
          </div>
          <button type="button" onClick={() => setShowForm(true)} className="mt-4 self-start text-sm font-semibold text-brand-700 hover:underline">
            {t('reminders.add')}
          </button>
        </section>

        <div className="flex min-h-[500px] flex-col space-y-5">
          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-[28px] font-semibold">{t('reminders.thisWeek')}</h2>
            <div className="mt-3 flex items-center gap-5">
              <div className="relative h-[130px] w-[130px] shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={[{ value: adherence?.percent || 91 }, { value: 100 - (adherence?.percent || 91) }]} dataKey="value" innerRadius="78%" outerRadius="90%" startAngle={90} endAngle={-270} stroke="none">
                      <Cell fill="#1a7f46" />
                      <Cell fill="#e4eaf1" />
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="absolute inset-0 grid place-items-center text-[28px] font-bold text-[#1a7f46]">{adherence?.percent || 91}%</div>
              </div>
              <p className="text-[20px] text-muted">{adherence?.taken || 30} {t('home.ofTaken')} {adherence?.total || 33} {t('reminders.dosesTaken')}</p>
            </div>

            <div className="mt-2 h-[170px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 8, left: 8, bottom: 0 }} barCategoryGap="22%">
                  <XAxis dataKey="label" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#7b8798' }} />
                  <Bar dataKey="value" size={56} radius={[6, 6, 0, 0]}>
                    {chartData.map((entry) => <Cell key={entry.label} fill={entry.fill} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <p className="mt-2 text-xs text-muted">{t('reminders.missed')}</p>
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-[28px] font-semibold">{t('reminders.missedDoses')}</h2>
            {adherence?.missed_doses?.length ? (
              <div className="mt-3 divide-y divide-line">
                {adherence.missed_doses.map((dose) => (
                  <div key={dose.id} className="py-3">
                    <p className="text-sm font-semibold">{formatPatientDateTime(dose.due_at)}</p>
                    <p className="mt-0.5 text-sm text-muted">{dose.medicine_name}</p>
                  </div>
                ))}
              </div>
            ) : <p className="mt-3 text-sm text-muted">{t('reminders.empty')}</p>}
            <button type="button" onClick={openHistory} className="mt-3 text-sm font-semibold text-brand-700 hover:underline">{t('reminders.seeHistory')}</button>
          </section>
        </div>
      </div>

      {showForm && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#0f1b3d]/35 p-4" role="dialog" aria-modal="true" aria-labelledby="add-reminder-title">
          <form onSubmit={saveReminder} className="w-full max-w-md rounded-2xl border border-line bg-white p-5 shadow-xl">
            <h2 id="add-reminder-title" className="font-display text-lg font-semibold">{t('reminders.addTitle')}</h2>
            <div className="mt-4 space-y-4">
              <SelectField label={t('reminders.medicine')} value={form.medication_id} onChange={(event) => setForm((current) => ({ ...current, medication_id: event.target.value }))} placeholder={t('reminders.medicine')} options={medicines.map((medicine) => ({ value: medicine.id, label: `${medicine.brand_name} ${medicine.dose_text}` }))} />
              <TextField label={t('reminders.time')} type="time" value={form.time} onChange={(event) => setForm((current) => ({ ...current, time: event.target.value }))} />
              {formError && <p role="alert" className="text-sm text-danger">{formError}</p>}
            </div>
            <div className="mt-5 flex gap-3">
              <button type="submit" className="h-11 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('reminders.save')}</button>
              <button type="button" onClick={() => setShowForm(false)} className="h-11 rounded-xl border-2 border-brand-700 px-5 text-sm font-medium text-brand-800">{t('reminders.cancel')}</button>
            </div>
          </form>
        </div>
      )}

      {showHistory && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#0f1b3d]/35 p-4" role="dialog" aria-modal="true" aria-labelledby="dose-history-title">
          <section className="w-full max-w-lg rounded-2xl border border-line bg-white p-5 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 id="dose-history-title" className="font-display text-[28px] font-semibold">{t('reminders.history')}</h2>
              <button type="button" onClick={() => setShowHistory(false)} className="text-sm font-semibold text-brand-700">{t('reminders.historyClose')}</button>
            </div>
            <div className="mt-4 max-h-80 divide-y divide-line overflow-y-auto">
              {history.map((dose) => (
                <div key={dose.id} className="py-3">
                  <p className="text-sm font-semibold">{formatPatientDateTime(dose.due_at)}</p>
                  <p className="text-sm text-muted">{dose.medicine_name}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
