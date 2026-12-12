// Alert list for doctors and nurses: open alerts by default, with resolved
// ones a click away. Updates live.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import AlertActions from '../../components/clinical/AlertActions.jsx'
import { RiskChip } from '../../components/clinical/Risk.jsx'
import { Badge, Card, EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { listAlerts } from '../../services/clinicalApi.js'
import { fmtAgo, fmtDateTime, STATUS_STYLE } from '../../utils/format.js'

export default function AlertsPage() {
  const { user } = useAuth()
  const [status, setStatus] = useState('open')
  const load = useCallback(() => listAlerts({ status }), [status])
  const { data: alerts, error, loading, reload, refresh } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 400)
  useLiveEvent(debounced, ['alert.*'])
  const base = `/${user.role}`

  return (
    <div>
      <PageHeader
        title={user.role === 'nurse' ? 'Bedside alerts' : 'Alerts'}
        subtitle={user.role === 'nurse' ? 'Alerts for the patients assigned to you.' : 'Sepsis alerts for patients in your ward.'}
        actions={
          <div className="flex rounded-xl border border-line bg-white p-1">
            {['open', 'resolved', 'all'].map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setStatus(s)}
                className={`rounded-lg px-3 py-1.5 text-sm font-semibold capitalize ${status === s ? 'bg-brand-700 text-white' : 'text-muted'}`}
              >
                {s}
              </button>
            ))}
          </div>
        }
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
      {loading && !alerts ? (
        <Spinner />
      ) : !alerts?.length ? (
        <EmptyState title={status === 'open' ? 'No open alerts' : 'No alerts'}>The system stays quiet until a patient’s risk crosses the threshold.</EmptyState>
      ) : (
        <div className="space-y-3">
          {alerts.map((a) => (
            <Card key={a.id} bodyClassName="p-4">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge className={a.severity === 'critical' ? 'bg-red-600 text-white' : 'bg-orange-500 text-white'}>{a.severity}</Badge>
                    <Badge className={STATUS_STYLE[a.status]}>{a.status}</Badge>
                    <RiskChip score={a.risk_score} threshold={a.threshold} />
                    <span className="text-xs text-muted">raised {fmtAgo(a.raised_at)}</span>
                  </div>
                  <Link to={`${base}/alerts/${a.id}`} className="mt-2 block font-semibold text-ink hover:text-brand-700">
                    {a.title}
                  </Link>
                  <p className="mt-1 text-sm text-muted">{a.summary}</p>
                  {a.resolved_at && (
                    <p className="mt-1 text-sm text-emerald-700">
                      Resolved by {a.resolved_by} at {fmtDateTime(a.resolved_at)}: {a.resolution_note}
                    </p>
                  )}
                </div>
                <AlertActions alert={a} role={user.role} onChange={() => refresh()} compact />
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
