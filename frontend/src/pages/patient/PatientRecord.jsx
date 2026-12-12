// Patient hospital record: the patient's own hospital record in plain words (English
// and Urdu) - where they are, their latest readings with a simple
// "usual / outside usual range" label, and a clear reminder that their
// care team makes every decision. Updates live.
// Belongs to: Module 7 Patient Portal (first part), Module 8 (frontend side).

import { useCallback } from 'react'
import { Card, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { getMyRecord } from '../../services/clinicalApi.js'
import { errorCode } from '../../services/authApi.js'
import { VITAL_LABELS, fmtAgo, fmtDateTime, fmtReading, readingIsAbnormal } from '../../utils/format.js'

const SHOWN = ['heart_rate', 'respiratory_rate', 'systolic_bp', 'temperature', 'spo2', 'consciousness']

const PLAIN = {
  heart_rate: 'How fast your heart is beating',
  respiratory_rate: 'How many breaths you take each minute',
  systolic_bp: 'The top number of your blood pressure',
  temperature: 'Your body temperature',
  spo2: 'How much oxygen is in your blood',
  consciousness: 'How alert and awake you are',
}

function statusMessage(record) {
  if (record.open_alert) {
    return {
      tone: 'border-amber-300 bg-amber-50',
      en: 'Your care team has been asked to check on you. Some of your readings have changed and a nurse or doctor will see you soon.',
      ur: 'آپ کی دیکھ بھال کرنے والی ٹیم کو آپ کو دیکھنے کے لیے کہا گیا ہے۔ نرس یا ڈاکٹر جلد آپ سے ملیں گے۔',
    }
  }
  return {
    tone: 'border-emerald-200 bg-emerald-50',
    en: 'Your readings are being watched all the time. Your care team will be told straight away if anything changes.',
    ur: 'آپ کی ریڈنگز پر مسلسل نظر رکھی جا رہی ہے۔ کوئی تبدیلی ہوئی تو آپ کی ٹیم کو فوراً بتایا جائے گا۔',
  }
}

export default function PatientRecord() {
  const { user } = useAuth()
  const load = useCallback(() => getMyRecord().catch((err) => (errorCode(err) === 'no_record' ? null : Promise.reject(err))), [])
  const { data: record, error, loading, reload, refresh } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 800)
  useLiveEvent(debounced)

  if (loading && record === null && !error) return <Spinner />

  return (
    <div className="space-y-5">
      <PageHeader title={`Hello, ${user.full_name.split(' ')[0]}`} subtitle="Your hospital record, in plain words." />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>

      {!record || record.status !== 'admitted' ? (
        <Card>
          <p className="font-semibold text-ink">You are not admitted to the hospital right now.</p>
          <p className="mt-1 text-sm text-muted">
            When you are admitted, ask the ward staff to link your account. Your readings will then appear here.
          </p>
        </Card>
      ) : (
        <>
          {(() => {
            const s = statusMessage(record)
            return (
              <div className={`rounded-2xl border p-5 ${s.tone}`}>
                <p className="text-lg font-semibold text-ink">{s.en}</p>
                <p className="mt-2 text-lg text-ink/80" dir="rtl" lang="ur">
                  {s.ur}
                </p>
              </div>
            )
          })()}

          <Card title="Where you are">
            <dl className="grid gap-4 text-sm sm:grid-cols-4">
              <div><dt className="text-muted">Ward</dt><dd className="text-lg font-semibold text-ink">{record.ward ?? '—'}</dd></div>
              <div><dt className="text-muted">Bed</dt><dd className="text-lg font-semibold text-ink">{record.bed ?? '—'}</dd></div>
              <div><dt className="text-muted">Admitted</dt><dd className="text-lg font-semibold text-ink">{fmtDateTime(record.admitted_at)}</dd></div>
              <div><dt className="text-muted">Your nurse</dt><dd className="text-lg font-semibold text-ink">{record.nurse?.full_name ?? '—'}</dd></div>
            </dl>
          </Card>

          <Card title="Your latest readings">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {SHOWN.map((k) => {
                const r = record.latest_vitals[k]
                if (!r) return null
                const unusual = readingIsAbnormal(k, r)
                return (
                  <div key={k} className={`rounded-xl border p-4 ${unusual ? 'border-amber-300 bg-amber-50' : 'border-line/70'}`}>
                    <p className="text-sm font-semibold text-ink">{VITAL_LABELS[k]}</p>
                    <p className="text-xs text-muted">{PLAIN[k]}</p>
                    <p className="mt-2 font-display text-3xl font-bold text-ink">
                      {fmtReading(k, r)} <span className="text-base font-medium text-muted">{r.unit}</span>
                    </p>
                    <p className={`mt-1 text-sm font-medium ${unusual ? 'text-amber-700' : 'text-emerald-700'}`}>
                      {unusual ? 'Outside the usual range' : 'In the usual range'}
                    </p>
                    <p className="text-xs text-muted">{fmtAgo(r.recorded_at)}</p>
                  </div>
                )
              })}
            </div>
          </Card>
        </>
      )}

      <p className="rounded-xl bg-white px-4 py-3 text-sm text-muted shadow-sm">
        This information is for guidance only. Always speak to your doctor or nurse before changing anything about your treatment.
        <span className="mt-1 block" dir="rtl" lang="ur">
          یہ معلومات صرف رہنمائی کے لیے ہیں۔ علاج میں کوئی بھی تبدیلی کرنے سے پہلے اپنے ڈاکٹر سے ضرور بات کریں۔
        </span>
      </p>
    </div>
  )
}
