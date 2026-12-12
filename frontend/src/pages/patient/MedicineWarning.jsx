// Medicine warning details. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Button from '../../components/ui/Button.jsx'
import { t } from '../../i18n/index.js'
import { acknowledgePortalWarning, getPortalWarning, portalErrorMessage } from '../../services/portalApi.js'

const suggestedQuestions = [
  'What can I take for pain instead?',
  'Is Disprin still safe for me?',
  'What are signs of stomach bleeding?',
]

export default function MedicineWarning() {
  const { warningId } = useParams()
  const navigate = useNavigate()
  const [warning, setWarning] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [discussed, setDiscussed] = useState(false)

  async function loadWarning() {
    setLoading(true)
    setError('')
    try {
      setWarning(await getPortalWarning(warningId))
    } catch (err) {
      setError(portalErrorMessage(err, t('warning.error')))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let ignore = false
    getPortalWarning(warningId)
      .then((data) => { if (!ignore) { setWarning(data); setDiscussed(data.status === 'acknowledged') } })
      .catch((err) => { if (!ignore) setError(portalErrorMessage(err, t('warning.error'))) })
      .finally(() => { if (!ignore) setLoading(false) })
    return () => { ignore = true }
  }, [warningId])

  async function markDiscussed() {
    try {
      const updated = await acknowledgePortalWarning(warningId)
      setWarning(updated)
      setDiscussed(true)
    } catch (err) {
      setError(portalErrorMessage(err, t('warning.error')))
    }
  }

  function downloadSummary() {
    if (!warning) return
    const summary = [
      warning.title,
      '',
      `${t('warning.whatMeans')}:`,
      warning.what_it_means,
      '',
      `${t('warning.whatCanDo')}:`,
      ...(warning.what_you_can_do || []).map((item) => `- ${item}`),
      '',
      `${t('warning.whereFrom')}:`,
      ...(warning.sources || []).map((source) => `- ${source.label}${source.url ? `: ${source.url}` : ''}`),
    ].join('\n')
    const url = URL.createObjectURL(new Blob([summary], { type: 'text/plain;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'salus-medicine-warning-summary.txt'
    link.click()
    URL.revokeObjectURL(url)
  }

  if (loading) {
    return <div className="grid min-h-[420px] place-items-center text-sm text-muted" role="status">{t('warning.loading')}</div>
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-danger/20 bg-white p-8 text-center shadow-sm">
        <p role="alert" className="text-sm text-danger">{error}</p>
        <button type="button" onClick={loadWarning} className="mt-4 h-10 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('warning.tryAgain')}</button>
      </div>
    )
  }

  if (!warning) {
    return <div className="rounded-2xl border border-line bg-white p-10 text-center text-sm text-muted">{t('warning.empty')}</div>
  }

  const checkedDate = warning.checked_at
    ? new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(warning.checked_at))
    : ''

  return (
    <div>
      <button type="button" onClick={() => navigate('/patient/medicines')} className="text-sm font-medium text-brand-700 hover:underline">← {t('warning.back')}</button>

      <div className="mt-4 grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
        <div className="space-y-5">
          <section className="rounded-2xl border border-patient-warning/70 bg-patient-warning-bg p-5">
            <p className="text-sm font-medium text-[#a85b00]">{t('warning.checkDoctor')}</p>
            <h1 className="mt-2 font-display text-2xl font-bold text-ink">{warning.title}</h1>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-patient-warning/20 bg-white px-4 py-3">
                <p className="font-semibold">{warning.medicine_a.brand_name}</p>
                <p className="mt-1 text-xs text-muted">{warning.medicine_a.added_by}</p>
              </div>
              {warning.medicine_b && (
                <div className="rounded-xl border border-patient-warning/20 bg-white px-4 py-3">
                  <p className="font-semibold">{warning.medicine_b.brand_name}</p>
                  <p className="mt-1 text-xs text-muted">{warning.medicine_b.added_by}</p>
                </div>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('warning.whatMeans')}</h2>
            <p className="mt-3 text-sm leading-relaxed text-ink">{warning.what_it_means}</p>
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('warning.whatCanDo')}</h2>
            <ul className="mt-3 space-y-3">
              {(warning.what_you_can_do || []).map((item) => (
                <li key={item} className="flex items-start gap-3 text-sm text-ink">
                  <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-patient-success-bg text-xs text-patient-success">✓</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </section>

          <div className="flex flex-wrap gap-3">
            <Button type="button" variant="outline" className="w-auto px-5" onClick={downloadSummary}>{t('warning.download')}</Button>
            <Button type="button" className="w-auto px-5" onClick={markDiscussed} disabled={discussed}>
              {discussed ? t('warning.discussed') : t('warning.markDiscussed')}
            </Button>
          </div>
        </div>

        <aside className="space-y-5">
          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('warning.whereFrom')}</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">This warning is based on the official drug labels and interaction checks.</p>
            <div className="mt-3 space-y-2">
              {(warning.sources || []).map((source) => (
                source.url ? (
                  <a key={source.label} href={source.url} target="_blank" rel="noreferrer" className="block text-sm font-medium text-brand-700 hover:underline">↗ {source.label}</a>
                ) : (
                  <p key={source.label} className="text-sm text-brand-700">↗ {source.label}</p>
                )
              ))}
            </div>
            {checkedDate && <p className="mt-4 text-xs text-muted">{t('warning.checkedToday')}: {checkedDate}</p>}
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('warning.askAbout')}</h2>
            <div className="mt-3 space-y-2">
              {suggestedQuestions.map((question) => (
                <button
                  key={question}
                  type="button"
                  onClick={() => navigate('/patient/ask', { state: { question } })}
                  className="w-full rounded-lg border border-line bg-white px-3 py-2.5 text-left text-sm text-brand-700 hover:border-brand-500 hover:bg-brand-50"
                >
                  {question}
                </button>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </div>
  )
}
