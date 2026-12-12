// Full audit log: every sign-in and important action, who did it and when,
// filterable by action and paged.
// Belongs to: Module 9 Login & Role-Based Access, Module 10 Admin Panel (frontend side).

import { useCallback, useState } from 'react'
import { Badge, Btn, Card, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import useAsync from '../../hooks/useAsync.js'
import { getAuditLogs } from '../../services/clinicalApi.js'
import { ACTION_LABEL, fmtDateTime } from '../../utils/format.js'

const FILTERS = [
  ['', 'Everything'],
  ['auth', 'Sign-ins'],
  ['alert', 'Alerts'],
  ['patient', 'Patients'],
  ['observation', 'Readings'],
  ['setting', 'Settings'],
  ['admin', 'Account decisions'],
]

function detailText(details) {
  const entries = Object.entries(details ?? {}).filter(([, v]) => v !== null && v !== '' && typeof v !== 'object')
  return entries.map(([k, v]) => `${k.replaceAll('_', ' ')}: ${v}`).join(' · ')
}

export default function AuditLog() {
  const [action, setAction] = useState('')
  const [page, setPage] = useState(1)
  const load = useCallback(() => getAuditLogs({ action: action || undefined, page, page_size: 25 }), [action, page])
  const { data, error, loading, reload } = useAsync(load, [load])
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  return (
    <div className="space-y-5">
      <PageHeader
        title="Audit log"
        subtitle="Who did what, and when."
        actions={
          <select
            value={action}
            onChange={(e) => {
              setAction(e.target.value)
              setPage(1)
            }}
            className="h-10 rounded-xl border border-line bg-white px-3 text-sm"
          >
            {FILTERS.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        }
      />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
      <Card bodyClassName="p-0">
        {loading && !data ? (
          <Spinner />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-sm">
              <thead className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
                <tr>
                  <th className="px-5 py-3">When</th>
                  <th className="px-5 py-3">Who</th>
                  <th className="px-5 py-3">Action</th>
                  <th className="px-5 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line/60">
                {data?.items.map((a) => (
                  <tr key={a.id}>
                    <td className="whitespace-nowrap px-5 py-3 text-muted">{fmtDateTime(a.at)}</td>
                    <td className="px-5 py-3">
                      {a.actor_type === 'system' ? <Badge className="bg-violet-100 text-violet-800">SALUS</Badge> : a.actor ?? '—'}
                    </td>
                    <td className="px-5 py-3 font-medium text-ink">{ACTION_LABEL[a.action] ?? a.action}</td>
                    <td className="px-5 py-3 text-muted">
                      {detailText(a.details)}
                      {a.ip_address ? ` · IP ${a.ip_address}` : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <div className="flex items-center justify-between text-sm text-muted">
        <span>{data?.total ?? 0} entries</span>
        <div className="flex items-center gap-2">
          <Btn variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </Btn>
          <span>
            Page {page} of {pages}
          </span>
          <Btn variant="secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </Btn>
        </div>
      </div>
    </div>
  )
}
