// Administrator Overview: accounts and approvals waiting, alerts raised /
// acknowledged / escalated / resolved over a chosen period, system health
// (database, data arrival, risk model run time), and live activity from
// the audit log. Refreshes on live events and every 15 seconds.
// Belongs to: Module 9 Login & Role-Based Access, Module 10 Admin Panel (frontend side).

import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge, Card, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useLiveEvent } from '../../context/LiveContext.jsx'
import useAsync, { useDebounced } from '../../hooks/useAsync.js'
import { getAdminOverview, getAuditLogs } from '../../services/clinicalApi.js'
import { ACTION_LABEL, fmtAgo } from '../../utils/format.js'

function Stat({ label, value, hint, to, tone = 'text-ink' }) {
  const body = (
    <div className="h-full rounded-2xl border border-line/70 bg-white p-4 shadow-sm transition hover:shadow-md">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
      <p className={`mt-1 font-display text-3xl font-bold ${tone}`}>{value ?? '—'}</p>
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  )
  return to ? <Link to={to}>{body}</Link> : body
}

function HealthRow({ label, value, ok = true }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2 text-sm">
      <span className="flex items-center gap-2 text-muted">
        <span className={`size-2 rounded-full ${ok ? 'bg-emerald-500' : 'bg-red-500'}`} />
        {label}
      </span>
      <span className="text-right font-medium text-ink">{value}</span>
    </div>
  )
}


export default function AdminOverview() {
  const [hours, setHours] = useState(24)
  const load = useCallback(async () => {
    const [overview, activity] = await Promise.all([getAdminOverview(hours), getAuditLogs({ page_size: 12 })])
    return { overview, activity }
  }, [hours])
  const { data, error, loading, reload, refresh } = useAsync(load, [load])
  const debounced = useDebounced(refresh, 1000)
  useLiveEvent(debounced, ['alert.*'])
  useEffect(() => {
    const t = setInterval(refresh, 15000)
    return () => clearInterval(t)
  }, [refresh])

  if (loading && !data) return <Spinner />
  if (!data) return <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
  const { overview: o, activity } = data
  const h = o.health

  return (
    <div className="space-y-5">
      <PageHeader
        title="Administrator overview"
        subtitle="Accounts, alerts and system health, live."
        actions={
          <select value={hours} onChange={(e) => setHours(Number(e.target.value))} className="h-10 rounded-xl border border-line bg-white px-3 text-sm">
            <option value={1}>Last hour</option>
            <option value={24}>Last 24 hours</option>
            <option value={168}>Last 7 days</option>
            <option value={720}>Last 30 days</option>
          </select>
        }
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Staff awaiting approval" value={o.accounts.awaiting_approval} to="/admin/account-requests"
          tone={o.accounts.awaiting_approval ? 'text-amber-600' : 'text-ink'} hint="review account requests →" />
        <Stat label="Signed in" value={o.accounts.signed_in} hint={`${o.accounts.live_connections} live dashboard connection(s)`} />
        <Stat label="Admitted patients" value={o.patients.admitted} />
        <Stat label="Open alerts" value={o.alerts.open} tone={o.alerts.open ? 'text-red-600' : 'text-ink'} />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Alerts in this period" className="xl:col-span-2">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              ['Raised', o.alerts.raised, 'text-red-600'],
              ['Acknowledged', o.alerts.acknowledged, 'text-blue-700'],
              ['Escalated', o.alerts.escalated, 'text-amber-600'],
              ['Resolved', o.alerts.resolved, 'text-emerald-700'],
            ].map(([label, value, tone]) => (
              <div key={label} className="rounded-xl bg-slate-50 p-4 text-center">
                <p className={`font-display text-3xl font-bold ${tone}`}>{value}</p>
                <p className="text-sm text-muted">{label}</p>
              </div>
            ))}
          </div>
          <p className="mt-4 text-sm text-muted">
            Average time to acknowledge:{' '}
            <span className="font-semibold text-ink">
              {o.alerts.avg_seconds_to_acknowledge == null ? '—' : `${Math.round(o.alerts.avg_seconds_to_acknowledge / 60)} min`}
            </span>
            {' · '}Active staff: {o.accounts.active_by_role.doctor ?? 0} doctors, {o.accounts.active_by_role.nurse ?? 0} nurses,{' '}
            {o.accounts.active_by_role.patient ?? 0} patients
          </p>
        </Card>

        <Card title="System health">
          <HealthRow label="Database" value={h.database === 'ok' ? `OK · ${h.database_ms} ms` : 'Unreachable'} ok={h.database === 'ok'} />
          <HealthRow label="Data arriving" value={`${h.readings_last_minute}/min · ${h.readings_last_hour}/h`} ok />
          <HealthRow label="Rejected readings (1 h)" value={h.rejected_last_hour} ok={h.rejected_last_hour === 0} />
          <HealthRow label="Last reading" value={fmtAgo(o.data.last_reading_at)} ok={!!o.data.last_reading_at} />
          <HealthRow label="Risk model" value={h.model.name === 'lstm' ? `LSTM v${h.model.version}` : `Early Warning Score v${h.model.version}`} />
          <HealthRow label="Model run time" value={h.model_runtime_ms_avg == null ? '—' : `${h.model_runtime_ms_avg} ms avg`} />
          <HealthRow label="Demo generator runs" value={`${o.data.generator_runs_running} running`} />
        </Card>
      </div>

      <Card title="Live activity" action={<Link to="/admin/audit-log" className="text-sm font-semibold text-brand-700 hover:underline">Full audit log →</Link>} bodyClassName="p-0">
        <ul className="divide-y divide-line/60">
          {activity.items.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-sm">
              <span className="flex items-center gap-2">
                <Badge className={a.actor_type === 'system' ? 'bg-violet-100 text-violet-800' : 'bg-slate-100 text-slate-700'}>
                  {a.actor_type === 'system' ? 'SALUS' : a.actor ?? 'unknown'}
                </Badge>
                <span className="text-ink">{ACTION_LABEL[a.action] ?? a.action}</span>
                {a.details?.patient_mrn && <span className="text-muted">· {a.details.patient_mrn}</span>}
              </span>
              <span className="text-xs text-muted">{fmtAgo(a.at)}</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  )
}
