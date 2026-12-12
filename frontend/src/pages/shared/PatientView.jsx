// One patient's record for doctors and nurses: live sepsis risk with its
// history against the alert threshold, how early the model warned compared
// with qSOFA and NEWS2, vital-sign and lab charts, the open alert, the
// bedside entry form and the timeline. Updates live.
// Belongs to: Module 2 Sepsis Prediction, Module 8 Doctor & Nurse Dashboard (frontend side).

import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import AlertActions from '../../components/clinical/AlertActions.jsx'
import { RiskChart, VitalChart } from '../../components/clinical/Charts.jsx'
import FeedBadge from '../../components/clinical/FeedBadge.jsx'
import { RiskChange, RiskMeter } from '../../components/clinical/Risk.jsx'
import Timeline from '../../components/clinical/Timeline.jsx'
import VitalsEntryForm from '../../components/clinical/VitalsEntryForm.jsx'
import { Badge, Btn, Card, ErrorBanner, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { errorMessage } from '../../services/authApi.js'
import * as api from '../../services/clinicalApi.js'
import { LAB_ORDER, NORMAL, UNITS, VITAL_LABELS, VITAL_ORDER, fmtAgo, fmtDateTime, fmtHours, pct, STATUS_STYLE } from '../../utils/format.js'

// Module 1's vitals-series -> the chart's series shape (label, unit, normal band).
function toSeries(s) {
  const points = s.points.map((p) => ({ t: p.effective_at, v: p.value }))
  const values = points.map((p) => p.v)
  const [low, high] = NORMAL[s.name] ?? [Math.min(...values), Math.max(...values)]
  return { kind: s.name, label: VITAL_LABELS[s.name] ?? s.name, unit: UNITS[s.name] ?? s.unit ?? '', normal_low: low, normal_high: high, points }
}

function EarlyWarning({ data }) {
  if (!data) return null
  const rows = [
    ['SALUS model crossed the threshold', data.model_first_alert_at, null],
    ['qSOFA became positive (≥ 2)', data.qsofa_first_positive_at, data.lead_over_qsofa_hours],
    ['NEWS2 reached high risk (≥ 7)', data.news2_first_high_at, data.lead_over_news2_hours],
  ]
  return (
    <Card title="Early warning vs bedside rules">
      <ul className="space-y-3 text-sm">
        {rows.map(([label, at, lead]) => (
          <li key={label} className="flex items-start justify-between gap-3">
            <span className="text-muted">{label}</span>
            <span className="text-right font-medium text-ink">
              {at ? fmtDateTime(at) : 'not yet'}
              {lead != null && lead > 0 && <span className="block text-xs font-semibold text-emerald-700">model was {fmtHours(lead)} earlier</span>}
              {lead != null && lead === 0 && <span className="block text-xs text-muted">same time as the model</span>}
              {lead != null && lead < 0 && <span className="block text-xs text-amber-700">model was {fmtHours(lead)} later</span>}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-xs text-muted">
        Measured on this patient&apos;s own readings. Earlier warning is the clinical goal: survival in sepsis falls with every hour of delay.
      </p>
    </Card>
  )
}

function NurseAssign({ patient, onDone }) {
  const [options, setOptions] = useState(null)
  const [nurseId, setNurseId] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    api.getAdmissionOptions().then(setOptions).catch((e) => setError(errorMessage(e)))
  }, [])
  async function save() {
    try {
      onDone(await api.assignNurse(patient.id, nurseId))
    } catch (e) {
      setError(errorMessage(e))
    }
  }
  return (
    <div className="flex flex-wrap items-center gap-2">
      <select value={nurseId} onChange={(e) => setNurseId(e.target.value)} className="h-10 rounded-xl border border-line bg-white px-3 text-sm">
        <option value="">Choose nurse…</option>
        {options?.nurses.map((n) => (
          <option key={n.id} value={n.id}>
            {n.full_name}
          </option>
        ))}
      </select>
      <Btn variant="secondary" disabled={!nurseId} onClick={save}>
        Assign
      </Btn>
      {error && <span className="text-sm text-danger">{error}</span>}
    </div>
  )
}

export default function PatientView() {
  const { patientId } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [hours, setHours] = useState(12)
  const [assigning, setAssigning] = useState(false)
  const [actionError, setActionError] = useState('')

  const load = useCallback(async () => {
    const [patient, vitals, history, early, timeline, model, alerts] = await Promise.all([
      api.getPatient(patientId),
      api.getVitalSeries(patientId, [...VITAL_ORDER, ...LAB_ORDER], hours),
      api.getRiskHistory(patientId, hours),
      api.getEarlyWarning(patientId),
      api.getTimeline(patientId),
      api.getModelInfo(),
      api.listAlerts({ patient_id: patientId, status: 'open' }),
    ])
    return { patient, vitals, history, early, timeline, model, alert: alerts[0] ?? null }
  }, [patientId, hours])

  const { data, error, loading, reload, refresh, setData } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 500)
  useLiveEvent((e) => e.patient_id === patientId && debounced())

  if (loading && !data) return <Spinner />
  if (error && !data) return <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
  const { patient, vitals, history, early, timeline, model, alert } = data
  const risk = patient.latest_risk
  const series = vitals.filter((s) => s.points.length).map(toSeries)
  const vitalSeries = VITAL_ORDER.map((k) => series.find((s) => s.kind === k)).filter(Boolean)
  const labSeries = LAB_ORDER.map((k) => series.find((s) => s.kind === k)).filter(Boolean)
  const base = `/${user.role}`

  async function exportFhir() {
    try {
      const bundle = await api.exportFhir(patient.id)
      const url = URL.createObjectURL(new Blob([JSON.stringify(bundle, null, 2)], { type: 'application/fhir+json' }))
      const a = Object.assign(document.createElement('a'), { href: url, download: `${patient.mrn}-fhir-bundle.json` })
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setActionError(errorMessage(e))
    }
  }

  async function discharge() {
    if (!window.confirm(`Discharge ${patient.full_name}? Their bed will be freed.`)) return
    try {
      await api.dischargePatient(patient.id)
      navigate(`${base}/dashboard`)
    } catch (e) {
      setActionError(errorMessage(e))
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to={user.role === 'nurse' ? '/nurse/station' : '/doctor/dashboard'} className="text-sm font-medium text-brand-700 hover:underline">
            ← Back
          </Link>
          <h1 className="mt-1 font-display text-2xl font-semibold tracking-tight text-ink sm:text-[28px]">{patient.full_name}</h1>
          <p className="mt-1 text-sm text-muted">
            {patient.mrn} · {patient.age} y · <span className="capitalize">{patient.sex}</span> · {patient.bed ?? 'no bed'}
            {patient.ward ? `, ${patient.ward}` : ''} · Admitted {fmtDateTime(patient.admitted_at)}
          </p>
          <p className="mt-1 text-sm text-ink">
            {patient.admission_reason && <span className="mr-3">Reason: {patient.admission_reason}</span>}
            <span className="text-muted">
              Doctor: {patient.attending_doctor?.full_name ?? '—'} · Nurse: {patient.nurse?.full_name ?? 'not assigned'}
            </span>
          </p>
          <div className="mt-2">
            <FeedBadge patient={patient} long />
          </div>
        </div>
        {user.role === 'doctor' && (
          <div className="flex flex-wrap gap-2">
            <Btn variant="secondary" onClick={() => setAssigning((s) => !s)}>
              {patient.nurse ? 'Change nurse' : 'Assign nurse'}
            </Btn>
            <Btn variant="secondary" onClick={exportFhir}>
              Export FHIR
            </Btn>
            <Btn variant="secondary" onClick={discharge}>
              Discharge
            </Btn>
          </div>
        )}
      </div>
      {assigning && (
        <NurseAssign
          patient={patient}
          onDone={(p) => {
            setAssigning(false)
            setData((d) => ({ ...d, patient: p }))
          }}
        />
      )}
      <ErrorBanner>{actionError}</ErrorBanner>

      {alert && (
        <div className={`rounded-2xl border-2 p-4 ${alert.severity === 'critical' ? 'border-red-400 bg-red-50' : 'border-orange-300 bg-orange-50'}`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="max-w-3xl">
              <div className="flex flex-wrap items-center gap-2">
                <Badge className={alert.severity === 'critical' ? 'bg-red-600 text-white' : 'bg-orange-500 text-white'}>
                  {alert.severity === 'critical' ? 'CRITICAL' : 'WARNING'}
                </Badge>
                <Badge className={STATUS_STYLE[alert.status]}>{alert.status}</Badge>
                <span className="text-xs text-muted">raised {fmtAgo(alert.raised_at)}</span>
              </div>
              <p className="mt-2 font-semibold text-ink">{alert.title}</p>
              <p className="mt-1 text-sm text-ink/80">{alert.summary}</p>
              <Link to={`${base}/alerts/${alert.id}`} className="mt-2 inline-block text-sm font-semibold text-brand-700 hover:underline">
                See full reasoning →
              </Link>
            </div>
            <AlertActions alert={alert} role={user.role} onChange={() => refresh()} compact />
          </div>
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Sepsis risk now">
          <RiskMeter score={risk?.risk_score} threshold={model.threshold} confidence={risk?.confidence} />
          <div className="mt-4 grid grid-cols-3 gap-3 text-center">
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-xs text-muted">1-hour change</p>
              <RiskChange change={risk?.change_1h} />
            </div>
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-xs text-muted">qSOFA</p>
              <p className={`font-bold ${risk?.qsofa_score >= 2 ? 'text-red-600' : 'text-ink'}`}>{risk?.qsofa_score ?? '—'}/3</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-xs text-muted">NEWS2</p>
              <p className={`font-bold ${risk?.news2_score >= 7 ? 'text-red-600' : 'text-ink'}`}>{risk?.news2_score ?? '—'}</p>
            </div>
          </div>
          {patient.latest_vitals.consciousness && (
            <p className="mt-3 text-sm text-ink">
              Consciousness:{' '}
              <span className={patient.latest_vitals.consciousness.text === 'alert' ? 'font-semibold' : 'font-semibold text-red-600'}>
                {patient.latest_vitals.consciousness.text}
              </span>
            </p>
          )}
          <p className="mt-3 text-xs text-muted">
            Last scored {fmtAgo(risk?.scored_at)} by the {model.name === 'lstm' ? 'LSTM model' : 'SALUS Early Warning Score'}.
          </p>
        </Card>

        <Card
          title="Risk over time"
          className="xl:col-span-2"
          action={
            <div className="flex gap-1">
              {[6, 12, 24].map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => setHours(h)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${hours === h ? 'bg-brand-700 text-white' : 'text-muted hover:bg-slate-100'}`}
                >
                  {h} h
                </button>
              ))}
            </div>
          }
        >
          <RiskChart history={history} threshold={model.threshold} />
          <p className="mt-1 text-xs text-muted">
            <span className="mr-1 inline-block size-2 rounded-full bg-violet-600" /> qSOFA positive at that time
          </p>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <Card title="Vital signs" bodyClassName="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
            {vitalSeries.length ? vitalSeries.map((s) => <VitalChart key={s.kind} series={s} />) : <p className="text-sm text-muted">No readings yet.</p>}
          </Card>
          {labSeries.length > 0 && (
            <Card title="Laboratory results" bodyClassName="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
              {labSeries.map((s) => (
                <VitalChart key={s.kind} series={s} height={100} />
              ))}
            </Card>
          )}
          <Card title="Record readings at the bedside">
            <VitalsEntryForm patientId={patient.id} onSaved={() => refresh()} />
          </Card>
        </div>
        <div className="space-y-5">
          <EarlyWarning data={early} />
          <Card title="Timeline">
            <div className="max-h-[640px] overflow-y-auto pr-1">
              <Timeline events={timeline} />
            </div>
          </Card>
        </div>
      </div>
      <p className="text-center text-xs text-muted">
        SALUS supports clinical decisions; it does not diagnose or treat. Every treatment decision is made by the doctor. Latest risk {pct(risk?.risk_score)}.
      </p>
    </div>
  )
}
