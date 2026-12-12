// Demo generator control (Module 1): play a patient scenario - e.g. Ali
// Raza's 8-hour sepsis decline - faster than real time and watch it flow
// through the whole system: readings, risk scoring, alerts. Runs are
// listed with live progress.
// Belongs to: Module 1 Data Intake (demonstration generator), Module 10 Admin Panel (frontend side).

import { useCallback, useEffect, useState } from 'react'
import { Badge, Btn, Card, EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import useAsync from '../../hooks/useAsync.js'
import { errorMessage } from '../../services/authApi.js'
import {
  getGeneratorTargets,
  getSettings,
  listGeneratorRuns,
  listScenarios,
  startGeneratorRun,
  stopGeneratorRun,
} from '../../services/clinicalApi.js'
import { fmtAgo } from '../../utils/format.js'

const SCENARIO_NAMES = {
  ali_raza_sepsis: 'Sepsis deterioration (Ali Raza, 8 h)',
  stable_patient: 'Stable patient (8 h)',
  recovering_patient: 'Recovering patient (8 h)',
}

const STATE_STYLE = {
  running: 'bg-emerald-100 text-emerald-800',
  finished: 'bg-slate-100 text-slate-700',
  stopped: 'bg-amber-100 text-amber-800',
  failed: 'bg-red-100 text-red-800',
}

function realDuration(hours, speed) {
  const seconds = Math.round((hours * 3600) / speed)
  return seconds >= 120 ? `${Math.round(seconds / 60)} min` : `${seconds} s`
}

export default function MonitorFeed() {
  const load = useCallback(async () => {
    const [scenarios, patients, settings] = await Promise.all([listScenarios(), getGeneratorTargets(), getSettings().catch(() => [])])
    const speed = settings.find((s) => s.key === 'generator_default_speed')?.value ?? 240
    return { scenarios, patients, speed }
  }, [])
  const { data, error, loading, reload } = useAsync(load, [load])
  const [runs, setRuns] = useState([])
  const [now, setNow] = useState(() => Date.now())
  const [scenario, setScenario] = useState('ali_raza_sepsis')
  const [patientId, setPatientId] = useState('')
  const [speed, setSpeed] = useState(null)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')

  const refreshRuns = useCallback(
    () =>
      listGeneratorRuns()
        .then((r) => {
          setRuns(r)
          setNow(Date.now())
        })
        .catch(() => {}),
    [],
  )
  useEffect(() => {
    refreshRuns()
    const t = setInterval(refreshRuns, 2000)
    return () => clearInterval(t)
  }, [refreshRuns])


  if (loading && !data) return <Spinner />
  const defaultPatient = data?.patients.find((p) => p.full_name === 'Ali Raza')?.id ?? data?.patients[0]?.id ?? ''
  const targetId = patientId || defaultPatient
  const speedValue = speed ?? data?.speed ?? 240
  const chosen = data?.scenarios.find((s) => s.key === scenario)
  const names = Object.fromEntries((data?.patients ?? []).map((p) => [p.id, p]))

  async function start() {
    setBusy(true)
    setActionError('')
    try {
      await startGeneratorRun({ scenario, patient_id: targetId, speed_factor: speedValue })
      refreshRuns()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function stop(id) {
    try {
      await stopGeneratorRun(id)
      refreshRuns()
    } catch (err) {
      setActionError(errorMessage(err))
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Demo generator"
        subtitle="Real hospital records cannot be used, so demonstration patients are driven by a scenario generator. Its readings travel the same path as real data: validation, FHIR storage, risk scoring and alerts."
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>

      {data && (
        <Card title="Start a scenario">
          {data.patients.length === 0 ? (
            <EmptyState title="No admitted patients">Admit a patient first.</EmptyState>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <label className="block text-sm">
                  <span className="text-xs font-medium text-muted">Scenario</span>
                  <select value={scenario} onChange={(e) => setScenario(e.target.value)} className="mt-1 h-10 w-full rounded-xl border border-line bg-white px-3">
                    {data.scenarios.filter((s) => s.key !== 'physionet_replay').map((s) => (
                      <option key={s.key} value={s.key}>
                        {SCENARIO_NAMES[s.key] ?? s.key}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-sm">
                  <span className="text-xs font-medium text-muted">Patient</span>
                  <select value={targetId} onChange={(e) => setPatientId(e.target.value)} className="mt-1 h-10 w-full rounded-xl border border-line bg-white px-3">
                    {data.patients.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.full_name} · {p.mrn} · {p.bed ?? 'no bed'}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-sm">
                  <span className="text-xs font-medium text-muted">Speed</span>
                  <select value={speedValue} onChange={(e) => setSpeed(Number(e.target.value))} className="mt-1 h-10 w-full rounded-xl border border-line bg-white px-3">
                    {[...new Set([60, 120, 240, 480, 600, data.speed])].sort((a, b) => a - b).map((v) => (
                      <option key={v} value={v}>
                        {v}× ({realDuration(chosen?.duration_hours ?? 8, v)})
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              {chosen && <p className="text-sm text-muted">{chosen.description}</p>}
              <div className="flex items-center gap-3">
                <Btn loading={busy} disabled={!targetId} onClick={start}>
                  Start
                </Btn>
                {actionError && <span className="text-sm text-danger">{actionError}</span>}
              </div>
            </div>
          )}
        </Card>
      )}

      <Card title="Runs" bodyClassName="p-0">
        {runs.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No runs yet" />
          </div>
        ) : (
          <ul className="divide-y divide-line/60">
            {runs.slice(0, 15).map((run) => {
              const scen = data?.scenarios.find((s) => s.key === run.scenario)
              const totalSeconds = scen?.duration_hours ? (scen.duration_hours * 3600) / run.speed_factor : null
              const elapsed = (now - new Date(run.started_at).getTime()) / 1000
              const progress = totalSeconds ? Math.min(1, elapsed / totalSeconds) : null
              return (
                <li key={run.id} className="px-5 py-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-ink">
                        {SCENARIO_NAMES[run.scenario] ?? run.scenario}
                        <span className="font-normal text-muted"> · {names[run.patient_id]?.full_name ?? 'patient'}</span>
                      </p>
                      <p className="text-xs text-muted">
                        started {fmtAgo(run.started_at)} · {run.speed_factor}× · {run.readings_sent} readings
                        {run.error ? ` · ${run.error}` : ''}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge className={STATE_STYLE[run.status]}>{run.status}</Badge>
                      {run.status === 'running' && (
                        <Btn variant="secondary" onClick={() => stop(run.id)}>
                          Stop
                        </Btn>
                      )}
                    </div>
                  </div>
                  {run.status === 'running' && progress != null && (
                    <div className="mt-2 h-2 rounded-full bg-slate-100">
                      <div className="h-2 rounded-full bg-brand-600 transition-all duration-500" style={{ width: `${progress * 100}%` }} />
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </Card>
    </div>
  )
}
