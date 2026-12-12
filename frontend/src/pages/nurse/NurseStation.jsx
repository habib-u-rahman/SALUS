// Nurse Station: the nurse's assigned beds as cards (latest vitals, risk,
// open alert) with bedside alerts on top that she can acknowledge or
// escalate. Nurses never prescribe or change medicines. Updates live.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import AlertActions from '../../components/clinical/AlertActions.jsx'
import FeedBadge from '../../components/clinical/FeedBadge.jsx'
import { RiskChange, RiskChip } from '../../components/clinical/Risk.jsx'
import { Badge, Card, EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { getModelInfo, listAlerts, listPatients } from '../../services/clinicalApi.js'
import { VITAL_LABELS, fmtAgo, fmtReading, readingIsAbnormal, riskLevel, STATUS_STYLE } from '../../utils/format.js'

const SHOWN = ['heart_rate', 'respiratory_rate', 'systolic_bp', 'temperature', 'spo2', 'consciousness']

function BedCard({ patient, threshold }) {
  const level = riskLevel(patient.latest_risk?.risk_score, threshold)
  const ring = { critical: 'border-red-400 ring-2 ring-red-200', high: 'border-orange-300 ring-2 ring-orange-100' }[level] ?? 'border-line/70'
  return (
    <Link to={`/nurse/patients/${patient.id}`} className={`block rounded-2xl border bg-white p-4 shadow-sm transition hover:shadow-md ${ring}`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-display text-2xl font-bold text-brand-800">{patient.bed ?? '—'}</p>
          <p className="font-semibold text-ink">{patient.full_name}</p>
          <p className="text-xs text-muted">
            {patient.age} y · {patient.admission_reason ?? patient.mrn}
          </p>
        </div>
        <div className="text-right">
          <RiskChip score={patient.latest_risk?.risk_score} threshold={threshold} />
          <div className="mt-1">
            <RiskChange change={patient.latest_risk?.change_1h} />
          </div>
        </div>
      </div>
      <div className="mt-4 grid grid-cols-3 gap-2">
        {SHOWN.map((k) => {
          const r = patient.latest_vitals[k]
          const bad = readingIsAbnormal(k, r)
          return (
            <div key={k} className={`rounded-lg px-2 py-1.5 ${bad ? 'bg-red-50' : 'bg-slate-50'}`}>
              <p className="text-[11px] text-muted">{VITAL_LABELS[k]}</p>
              <p className={`font-semibold tabular-nums ${bad ? 'text-red-600' : 'text-ink'}`}>
                {fmtReading(k, r)} <span className="text-[10px] font-normal text-muted">{r?.unit}</span>
              </p>
            </div>
          )
        })}
      </div>
      <div className="mt-3 flex items-center justify-between text-xs text-muted">
        <span className="flex items-center gap-2">
          {patient.generator_run ? <FeedBadge patient={patient} /> : `Last reading ${fmtAgo(patient.latest_vitals.heart_rate?.recorded_at)}`}
        </span>
        {patient.open_alert && <Badge className={STATUS_STYLE[patient.open_alert.status]}>alert {patient.open_alert.status}</Badge>}
      </div>
    </Link>
  )
}

export default function NurseStation() {
  const load = useCallback(async () => {
    const [mine, alerts, model] = await Promise.all([
      listPatients({ mine: true }),
      listAlerts({ status: 'open' }),
      getModelInfo(),
    ])
    // No beds assigned yet: show the whole ward instead of an empty screen.
    const patients = mine.length ? mine : await listPatients()
    return { patients, alerts, model, assigned: mine.length > 0 }
  }, [])
  const { data, error, loading, reload, refresh } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 600)
  useLiveEvent(debounced, ['observation.created', 'prediction.created', 'alert.*'])

  if (loading && !data) return <Spinner />
  const { patients = [], alerts = [], model, assigned } = data ?? {}
  const threshold = model?.threshold ?? 0.75

  return (
    <div className="space-y-5">
      <PageHeader
        title={assigned || !data ? 'My patients' : 'Ward patients'}
        subtitle={
          assigned || !data
            ? 'Your assigned beds. Alerts appear here the moment they are raised.'
            : 'No beds are assigned to you yet, so the whole ward is shown.'
        }
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>

      {alerts.length > 0 && (
        <Card title={`Bedside alerts (${alerts.length})`} className="border-red-200">
          <div className="space-y-4">
            {alerts.map((a) => (
              <div key={a.id} className="flex flex-wrap items-start justify-between gap-3 border-b border-line/60 pb-4 last:border-0 last:pb-0">
                <div className="max-w-2xl">
                  <div className="flex items-center gap-2">
                    <Badge className={a.severity === 'critical' ? 'bg-red-600 text-white' : 'bg-orange-500 text-white'}>{a.severity}</Badge>
                    <Badge className={STATUS_STYLE[a.status]}>{a.status}</Badge>
                    <span className="text-xs text-muted">{fmtAgo(a.raised_at)}</span>
                  </div>
                  <Link to={`/nurse/alerts/${a.id}`} className="mt-1 block font-semibold text-ink hover:text-brand-700">
                    {a.title}
                  </Link>
                  <p className="text-sm text-muted">{a.summary}</p>
                </div>
                <AlertActions alert={a} role="nurse" onChange={() => refresh()} compact />
              </div>
            ))}
          </div>
        </Card>
      )}

      {patients.length === 0 ? (
        <EmptyState title="No patients assigned">A doctor assigns patients to you when they are admitted.</EmptyState>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
          {patients.map((p) => (
            <BedCard key={p.id} patient={p} threshold={threshold} />
          ))}
        </div>
      )}
    </div>
  )
}
