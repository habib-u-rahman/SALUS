// Doctor Dashboard: every patient in the doctor's ward ranked by sepsis
// risk with their latest vital signs, open alerts at the top, and patient
// admission. Updates live as readings, scores and alerts arrive.
// Belongs to: Module 2 Sepsis Prediction, Module 8 Doctor & Nurse Dashboard (frontend side).

import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FeedBadge from '../../components/clinical/FeedBadge.jsx'
import { RiskChange, RiskChip } from '../../components/clinical/Risk.jsx'
import { Badge, Btn, Card, EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { getModelInfo, listAlerts, listPatients } from '../../services/clinicalApi.js'
import { VITAL_LABELS, fmtAgo, fmtReading, pct, readingIsAbnormal, riskLevel, STATUS_STYLE } from '../../utils/format.js'
import AdmitPatientModal from './AdmitPatientModal.jsx'

const COLUMNS = ['heart_rate', 'respiratory_rate', 'systolic_bp', 'temperature', 'spo2', 'consciousness']

function Stat({ label, value, tone = 'text-ink', hint }) {
  return (
    <div className="rounded-2xl border border-line/70 bg-white p-4 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
      <p className={`mt-1 font-display text-3xl font-bold ${tone}`}>{value}</p>
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  )
}

export function PatientTable({ patients, threshold, basePath }) {
  const navigate = useNavigate()
  if (!patients.length) return <EmptyState title="No admitted patients">Patients admitted to this ward appear here.</EmptyState>
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[860px] text-sm">
        <thead>
          <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
            <th className="px-4 py-3">Bed</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Sepsis risk</th>
            {COLUMNS.map((k) => (
              <th key={k} className="px-3 py-3 text-right">
                {VITAL_LABELS[k]}
              </th>
            ))}
            <th className="px-4 py-3">Alert</th>
            <th className="px-4 py-3">Last reading</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line/60">
          {patients.map((p) => {
            const level = riskLevel(p.latest_risk?.risk_score, threshold)
            return (
              <tr
                key={p.id}
                onClick={() => navigate(`${basePath}/patients/${p.id}`)}
                className={`cursor-pointer transition hover:bg-brand-50/60 ${level === 'critical' ? 'bg-red-50/60' : level === 'high' ? 'bg-orange-50/50' : ''}`}
              >
                <td className="whitespace-nowrap px-4 py-3 font-display font-bold text-ink">{p.bed ?? '—'}</td>
                <td className="px-4 py-3">
                  <p className="font-semibold text-ink">{p.full_name}</p>
                  <p className="text-xs text-muted">
                    {p.age} y · {p.admission_reason ?? p.mrn}
                    {p.nurse ? ` · ${p.nurse.full_name}` : ''}
                  </p>
                </td>
                <td className="whitespace-nowrap px-4 py-3">
                  <RiskChip score={p.latest_risk?.risk_score} threshold={threshold} />
                  <div className="mt-1">
                    <RiskChange change={p.latest_risk?.change_1h} />
                  </div>
                </td>
                {COLUMNS.map((k) => {
                  const r = p.latest_vitals[k]
                  return (
                    <td key={k} className={`px-3 py-3 text-right tabular-nums ${readingIsAbnormal(k, r) ? 'font-bold text-red-600' : 'text-ink'}`}>
                      {fmtReading(k, r)}
                    </td>
                  )
                })}
                <td className="px-4 py-3">
                  {p.open_alert ? (
                    <Badge className={STATUS_STYLE[p.open_alert.status]}>{p.open_alert.status}</Badge>
                  ) : (
                    <span className="text-xs text-muted">none</span>
                  )}
                </td>
                <td className="px-4 py-3 text-xs text-muted">
                  <FeedBadge patient={p} />
                  {!p.generator_run && <span>{fmtAgo(p.latest_vitals.heart_rate?.recorded_at)}</span>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function OpenAlertList({ alerts, basePath }) {
  if (!alerts.length) return null
  return (
    <div className="space-y-2">
      {alerts.map((a) => (
        <Link
          key={a.id}
          to={`${basePath}/alerts/${a.id}`}
          className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 px-4 py-3 transition hover:shadow-md ${
            a.severity === 'critical' ? 'border-red-400 bg-red-50' : 'border-orange-300 bg-orange-50'
          }`}
        >
          <div className="flex items-center gap-3">
            <span className={`size-3 animate-pulse rounded-full ${a.severity === 'critical' ? 'bg-red-600' : 'bg-orange-500'}`} />
            <div>
              <p className="font-semibold text-ink">{a.title}</p>
              <p className="text-xs text-muted">
                Raised {fmtAgo(a.raised_at)} · updated {a.occurrence_count} time{a.occurrence_count === 1 ? '' : 's'}
                {a.escalation_note ? ` · Nurse: "${a.escalation_note}"` : ''}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge className={STATUS_STYLE[a.status]}>{a.status}</Badge>
            <span className="text-sm font-semibold text-brand-700">Review →</span>
          </div>
        </Link>
      ))}
    </div>
  )
}

export default function DoctorDashboard() {
  const { user } = useAuth()
  const [admitting, setAdmitting] = useState(false)
  const load = useCallback(async () => {
    const [patients, alerts, model] = await Promise.all([listPatients(), listAlerts({ status: 'open' }), getModelInfo()])
    return { patients, alerts, model }
  }, [])
  const { data, error, loading, reload, refresh } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 600)
  useLiveEvent(debounced, ['observation.created', 'prediction.created', 'alert.*'])

  if (loading && !data) return <Spinner />
  const { patients = [], alerts = [], model } = data ?? {}
  const threshold = model?.threshold ?? 0.75
  const high = patients.filter((p) => (p.latest_risk?.risk_score ?? 0) >= threshold).length

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${user.ward ?? 'Ward'} overview`}
        subtitle="Patients ranked by sepsis risk. Readings, scores and alerts update live."
        actions={<Btn onClick={() => setAdmitting(true)}>Admit patient</Btn>}
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Admitted patients" value={patients.length} />
        <Stat label="Above threshold" value={high} tone={high ? 'text-red-600' : 'text-ink'} hint={`risk ≥ ${pct(threshold)}`} />
        <Stat label="Open alerts" value={alerts.length} tone={alerts.length ? 'text-orange-600' : 'text-ink'} />
        <Stat
          label="Risk model"
          value={model?.name === 'lstm' ? 'LSTM' : 'EWS'}
          hint={model?.name === 'lstm' ? 'trained on PhysioNet 2019' : 'SALUS Early Warning Score'}
        />
      </div>

      <OpenAlertList alerts={alerts} basePath="/doctor" />

      <Card title="Patients" bodyClassName="p-0">
        <PatientTable patients={patients} threshold={threshold} basePath="/doctor" />
      </Card>

      {admitting && <AdmitPatientModal onClose={() => setAdmitting(false)} onAdmitted={() => { setAdmitting(false); refresh() }} />}
    </div>
  )
}
