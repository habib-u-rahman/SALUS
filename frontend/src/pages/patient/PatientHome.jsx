// Patient Home dashboard. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/ui/Button.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import { getPortalHome, listPortalWarnings, markPortalDoseTaken, portalErrorMessage } from '../../services/portalApi.js'

function formatDoseTime(time) {
  if (!time) return ''
  const [hoursText, minutesText = '00'] = time.split(':')
  const hours = Number(hoursText)
  if (!Number.isFinite(hours)) return time
  const period = hours >= 12 ? 'PM' : 'AM'
  const displayHours = hours % 12 || 12
  return `${displayHours}:${minutesText} ${period}`
}

export default function PatientHome() {
  const navigate = useNavigate()
  const [home, setHome] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [question, setQuestion] = useState('')

  useEffect(() => {
    let ignore = false
    getPortalHome()
      .then((data) => { if (!ignore) setHome(data) })
      .catch((err) => { if (!ignore) setError(portalErrorMessage(err, t('home.error'))) })
      .finally(() => { if (!ignore) setLoading(false) })
    return () => { ignore = true }
  }, [])

  async function reloadHome() {
    setLoading(true)
    setError('')
    try {
      setHome(await getPortalHome())
    } catch (err) {
      setError(portalErrorMessage(err, t('home.error')))
    } finally {
      setLoading(false)
    }
  }

  async function takeDose(dose) {
    if (dose.status === 'taken') return
    try {
      await markPortalDoseTaken(dose.scheduled_dose_id)
      setHome((current) => {
        if (!current) return current
        const today_doses = current.today_doses.map((item) => item.scheduled_dose_id === dose.scheduled_dose_id ? { ...item, status: 'taken' } : item)
        return { ...current, today_doses, today_taken: today_doses.filter((item) => item.status === 'taken').length }
      })
    } catch (err) {
      setError(portalErrorMessage(err, t('home.error')))
    }
  }

  async function openTopWarning() {
    try {
      const warnings = await listPortalWarnings()
      navigate(`/patient/warnings/${warnings[0]?.id || 'warning-1'}`)
    } catch {
      navigate('/patient/warnings/warning-1')
    }
  }

  function askSalus() {
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion) return
    navigate('/patient/ask', { state: { question: trimmedQuestion } })
  }

  if (loading) {
    return <div className="grid min-h-[420px] place-items-center text-sm text-muted" role="status">{t('home.loading')}</div>
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-danger/20 bg-white p-8 text-center shadow-sm">
        <p role="alert" className="text-sm text-danger">{error}</p>
        <Button type="button" className="mx-auto mt-4 w-40" onClick={reloadHome}>{t('home.tryAgain')}</Button>
      </div>
    )
  }

  if (!home) return null

  const date = home.date
    ? new Intl.DateTimeFormat('en-US', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(`${home.date}T12:00:00`))
    : ''
  const firstName = home.full_name?.split(' ')[0] || 'Ayesha'
  const progress = home.today_total ? (home.today_taken / home.today_total) * 100 : 0
  const groups = home.prescriber_groups || []

  if (home.today_doses.length === 0 && home.medicines_total === 0) {
    return <div className="rounded-2xl border border-line bg-white p-10 text-center text-sm text-muted">{t('home.empty')}</div>
  }

  return (
    <div>
      <div>
        <h1 className="font-display text-3xl font-bold tracking-tight">{home.greeting || t('home.greeting')}, {firstName}</h1>
        <p className="mt-1 text-sm text-muted">{date}</p>
      </div>

      {home.open_warnings_count > 0 && (
        <section className="mt-5 flex items-center gap-4 rounded-xl border border-patient-warning/70 bg-patient-warning-bg px-5 py-4" aria-label="Medicine warning">
          <div className="grid size-8 shrink-0 place-items-center text-patient-warning" aria-hidden="true">
            <svg className="size-8" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M10.3 3.5 2.5 18a2 2 0 001.7 3h15.6a2 2 0 001.7-3L13.7 3.5a2 2 0 00-3.4 0z" /><path d="M12 9v4m0 4h.01" /></svg>
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-semibold text-[#a85b00]">{home.open_warnings_count} {t('home.warningCount')}</p>
            <p className="mt-1 text-sm text-[#7a4d00]">{home.top_warning_title}</p>
          </div>
          <button
            type="button"
            onClick={openTopWarning}
            className="h-10 shrink-0 rounded-xl border-2 border-patient-warning px-5 text-sm font-medium text-patient-warning transition hover:bg-patient-warning/5 focus:outline-none focus-visible:ring-4 focus-visible:ring-patient-warning/20"
          >
            {t('home.seeDetails')}
          </button>
        </section>
      )}

      <div className="mt-5 grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
        <section className="rounded-2xl border border-line bg-white p-5 shadow-[0_8px_24px_rgba(15,27,61,.06)]">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-semibold">{t('home.todaysDoses')}</h2>
            <p className="text-sm text-muted"><span className="font-medium text-brand-700">{home.today_taken}</span> {t('home.ofTaken')} {home.today_total} {t('home.takenCount')}</p>
          </div>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-[#e7edf5]" role="progressbar" aria-label="Today's dose progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(progress)}>
            <div className="h-full rounded-full bg-patient-success transition-all" style={{ width: `${progress}%` }} />
          </div>

          <div className="mt-4 divide-y divide-line/70">
            {home.today_doses.map((dose) => (
              <div key={dose.scheduled_dose_id} className="grid min-h-[70px] grid-cols-[74px_44px_minmax(0,1fr)_auto] items-center gap-3 py-2">
                <time className="text-sm text-ink">{formatDoseTime(dose.time)}</time>
                {dose.status === 'taken' ? (
                  <span className="grid size-8 place-items-center rounded-full border border-patient-success/20 bg-patient-success-bg text-patient-success" aria-label={t('home.taken')}>✓</span>
                ) : dose.status === 'due' ? (
                  <span className="grid size-8 place-items-center rounded-full border border-[#f0ae4d]/30 bg-[#fff7e8] text-[#c55d00]" aria-label={t('home.due')}>
                    <svg className="size-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><circle cx="10" cy="10" r="7" /><path d="M10 6v4l3 2" /></svg>
                  </span>
                ) : (
                  <span className="grid size-8 place-items-center rounded-full border border-brand-100 bg-brand-50 text-brand-700" aria-label={t('home.upcoming')}>
                    <svg className="size-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <rect x="3" y="6.5" width="14" height="7" rx="3.5" transform="rotate(-35 10 10)" />
                      <path d="M10.1 7.2l3.8 5.6" />
                    </svg>
                  </span>
                )}
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold">{dose.medicine_name}</p>
                  <p className="truncate text-xs text-muted">{dose.dose_text}{dose.timing_note ? ` · ${dose.timing_note}` : ''}</p>
                </div>
                {dose.status === 'taken' ? (
                  <span className="rounded-full border border-patient-success/20 bg-patient-success-bg px-3 py-1 text-xs font-medium text-patient-success">{t('home.taken')}</span>
                ) : dose.status === 'due' ? (
                  <button type="button" onClick={() => takeDose(dose)} className="rounded-full border border-[#f0ae4d]/30 bg-[#fff7e8] px-3 py-1 text-xs font-medium text-[#c55d00] hover:bg-[#fff1d5]">{t('home.due')}</button>
                ) : (
                  <span className="rounded-full border border-brand-100 bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700">{t('home.upcoming')}</span>
                )}
              </div>
            ))}
          </div>
        </section>

        <div className="space-y-5">
          <section className="rounded-2xl border border-line bg-white p-5 shadow-[0_8px_24px_rgba(15,27,61,.06)]">
            <h2 className="font-display text-lg font-semibold">{t('home.myMedicines')}</h2>
            <p className="mt-3 text-sm text-muted">
              <span className="mr-2 font-display text-4xl font-bold text-brand-700">{home.medicines_total}</span>
              {t('home.medicinesFrom')} {groups.filter((group) => group.label !== t('home.addedByMe')).length} {t('home.doctors')}
            </p>
            <div className="mt-3 space-y-2 text-sm">
              {groups.map((group) => (
                <div key={group.label} className="flex justify-between gap-3">
                  <span className="truncate">{group.label}</span>
                  <span className="shrink-0 font-medium">{group.count}</span>
                </div>
              ))}
            </div>
            <button type="button" onClick={() => navigate('/patient/medicines')} className="mt-3 text-sm font-semibold text-brand-700 hover:underline">{t('home.viewAll')} →</button>
          </section>

          <section className="rounded-2xl border border-line bg-white p-5 shadow-[0_8px_24px_rgba(15,27,61,.06)]">
            <h2 className="font-display text-lg font-semibold">{t('home.ask')}</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">{t('home.askDescription')}</p>
            <form className="mt-4 flex items-center gap-2" onSubmit={(event) => { event.preventDefault(); askSalus() }}>
              <TextField
                label=""
                aria-label="Ask SALUS"
                placeholder={t('home.askPlaceholder')}
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                className="[&>div:first-child]:hidden min-w-0 flex-1"
              />
              <Button type="submit" className="h-10 w-20 shrink-0 xl:h-11 xl:w-20">{t('home.askButton')}</Button>
            </form>
          </section>
        </div>
      </div>
    </div>
  )
}
