// Alert detail: what was flagged, the full reasoning trace (which readings,
// trends and bedside criteria led to it), who did what about it, and the
// actions allowed for this role. Used by doctors and nurses.
// Belongs to: Module 5 Multi-Agent Workflow (reasoning trace), Module 8 Doctor & Nurse Dashboard (frontend side).

import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import AlertActions from '../../components/clinical/AlertActions.jsx'
import { RiskMeter } from '../../components/clinical/Risk.jsx'
import ReasoningTrace from '../../components/clinical/ReasoningTrace.jsx'
import { Badge, Card, ErrorBanner, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync from '../../hooks/useAsync.js'
import { getAlert } from '../../services/clinicalApi.js'
import { fmtDateTime, pct, STATUS_STYLE } from '../../utils/format.js'

function Step({ label, who, at, note, done }) {
  return (
    <li className="flex gap-3">
      <span className={`mt-1 size-3 shrink-0 rounded-full ${done ? 'bg-brand-600' : 'bg-slate-200'}`} />
      <div>
        <p className={`text-sm font-semibold ${done ? 'text-ink' : 'text-muted'}`}>{label}</p>
        {done && (
          <p className="text-xs text-muted">
            {who ? `${who} · ` : ''}
            {fmtDateTime(at)}
          </p>
        )}
        {note && <p className="mt-0.5 text-sm text-ink">“{note}”</p>}
      </div>
    </li>
  )
}

export default function AlertDetail() {
  const { alertId } = useParams()
  const { user } = useAuth()
  const load = useCallback(() => getAlert(alertId), [alertId])
  const { data: alert, setData, error, loading, reload, refresh } = useAsync(load, [load])
  useLiveEvent((e) => e.data?.id === alertId && refresh(), ['alert.*'])

  if (loading && !alert) return <Spinner />
  if (error && !alert) return <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
  const base = `/${user.role}`

  return (
    <div className="space-y-5">
      <div>
        <Link to={`${base}/patients/${alert.patient.id}`} className="text-sm font-medium text-brand-700 hover:underline">
          ← {alert.patient.full_name}&apos;s record
        </Link>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Badge className={alert.severity === 'critical' ? 'bg-red-600 text-white' : 'bg-orange-500 text-white'}>
            {alert.severity.toUpperCase()}
          </Badge>
          <Badge className={STATUS_STYLE[alert.status]}>{alert.status}</Badge>
        </div>
        <h1 className="mt-2 font-display text-2xl font-semibold tracking-tight text-ink">{alert.title}</h1>
        <p className="mt-1 max-w-3xl text-ink/80">{alert.summary}</p>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <Card title="Why SALUS raised this alert">
            <ReasoningTrace trace={alert.reasoning_trace} />
          </Card>
        </div>
        <div className="space-y-5">
          <Card title="Risk">
            <RiskMeter score={alert.risk_score} threshold={alert.threshold} confidence={alert.reasoning_trace?.confidence} size="sm" />
            <p className="mt-3 text-sm text-muted">
              Peak {pct(alert.peak_risk_score)} · re-confirmed {alert.occurrence_count} time{alert.occurrence_count === 1 ? '' : 's'} since{' '}
              {fmtDateTime(alert.raised_at)}
            </p>
          </Card>
          <Card title="Response">
            <ol className="space-y-3">
              <Step label="Raised by SALUS" at={alert.raised_at} done />
              <Step label="Acknowledged" who={alert.acknowledged_by} at={alert.acknowledged_at} done={!!alert.acknowledged_at} />
              {(alert.escalated_at || user.role === 'nurse') && (
                <Step label="Escalated to doctor" who={alert.escalated_by} at={alert.escalated_at} note={alert.escalation_note} done={!!alert.escalated_at} />
              )}
              <Step label="Resolved by doctor" who={alert.resolved_by} at={alert.resolved_at} note={alert.resolution_note} done={!!alert.resolved_at} />
            </ol>
            <div className="mt-5">
              <AlertActions alert={alert} role={user.role} onChange={setData} />
            </div>
            {user.role === 'nurse' && (
              <p className="mt-3 text-xs text-muted">Nurses acknowledge and escalate; treatment decisions stay with the doctor.</p>
            )}
          </Card>
        </div>
      </div>
    </div>
  )
}
