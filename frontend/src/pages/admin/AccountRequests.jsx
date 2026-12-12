// Account requests: doctors and nurses who registered and wait for an
// administrator. The list shows the automatic checks; the review panel
// shows each check, what the account will be allowed to do, and the
// approve / reject / ask-for-more-information actions.
// Belongs to: Module 9 Login & Role-Based Access, Module 10 Admin Panel (frontend side).

import { useCallback, useState } from 'react'
import { Badge, Btn, Card, EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import useAsync from '../../hooks/useAsync.js'
import { errorMessage } from '../../services/authApi.js'
import {
  approveAccountRequest,
  getAccountRequest,
  listAccountRequests,
  rejectAccountRequest,
  requestAccountInfo,
} from '../../services/clinicalApi.js'
import { fmtAgo, fmtDateTime } from '../../utils/format.js'

const CHECK_LABEL = {
  email_verified: 'Email address verified',
  licence_format: 'Licence number format valid',
  hospital_email_domain: 'Uses a hospital email address',
  no_duplicate: 'Licence not used by another account',
}

const PERMISSION_LABEL = {
  view_ward_patients: 'See patients in their ward',
  act_on_alerts: 'Review and resolve alerts',
  approve_treatment_plans: 'Approve treatment plans',
  approve_medicine_changes: 'Approve medicine changes',
  use_ai_assistant: 'Use the assistant',
  record_vitals: 'Record vital signs',
  acknowledge_alerts: 'Acknowledge alerts',
  escalate_alerts: 'Escalate alerts to the doctor',
  complete_tasks: 'Complete nursing tasks',
}

function Review({ id, onDecided }) {
  const load = useCallback(() => getAccountRequest(id), [id])
  const { data: r, error, loading, reload } = useAsync(load, [load])
  const [mode, setMode] = useState(null)
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')

  async function act(fn) {
    setBusy(true)
    setActionError('')
    try {
      await fn()
      setMode(null)
      setText('')
      onDecided()
      reload()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  if (loading && !r) return <Spinner />
  if (!r) return <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
  const waiting = ['pending_approval', 'needs_info'].includes(r.status)

  return (
    <div className="space-y-5">
      <div>
        <p className="font-display text-xl font-semibold text-ink">{r.full_name}</p>
        <p className="text-sm capitalize text-muted">
          {r.role} · {r.ward ?? 'no ward'} · {r.licence_type === 'pmdc' ? 'PMDC' : 'Staff ID'} {r.licence_number}
        </p>
        <p className="text-sm text-muted">
          {r.email} · {r.mobile_number} · signed up {fmtDateTime(r.signed_up_at)}
        </p>
      </div>

      <div>
        <p className="text-sm font-semibold text-ink">
          Automatic checks ({r.checks_passed} of {r.checks_total} passed)
        </p>
        <ul className="mt-2 space-y-1.5">
          {Object.entries(r.checks).map(([key, c]) => (
            <li key={key} className="flex items-center gap-2 text-sm">
              <span className={`flex size-5 items-center justify-center rounded-full text-xs font-bold text-white ${c.passed ? 'bg-emerald-600' : 'bg-red-500'}`}>
                {c.passed ? '✓' : '!'}
              </span>
              <span className="text-ink">{CHECK_LABEL[key] ?? key}</span>
              {c.detail && <span className="text-muted">· {c.detail}</span>}
              {c.domain && <span className="text-muted">· @{c.domain}</span>}
            </li>
          ))}
        </ul>
      </div>

      <div>
        <p className="text-sm font-semibold text-ink">If approved, this account can</p>
        <ul className="mt-2 flex flex-wrap gap-2">
          {r.permissions.map((p) => (
            <li key={p}>
              <Badge className="bg-brand-50 text-brand-800">{PERMISSION_LABEL[p] ?? p}</Badge>
            </li>
          ))}
        </ul>
      </div>

      {r.info_request_message && <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">Asked for: {r.info_request_message}</p>}
      {r.rejection_reason && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">Rejected: {r.rejection_reason}</p>}

      {waiting && (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <Btn loading={busy && mode === null} onClick={() => act(() => approveAccountRequest(r.id))}>
              Approve
            </Btn>
            <Btn variant="secondary" onClick={() => setMode('info')}>
              Ask for more information
            </Btn>
            <Btn variant="danger" onClick={() => setMode('reject')}>
              Reject
            </Btn>
          </div>
          {mode && (
            <div className="rounded-xl border border-line bg-slate-50 p-3">
              <label className="text-sm font-medium text-ink" htmlFor="decision-text">
                {mode === 'reject' ? 'Reason for rejection (sent to the applicant)' : 'What do you need from the applicant?'}
              </label>
              <textarea id="decision-text" rows={2} value={text} onChange={(e) => setText(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm outline-none focus:border-brand-600" />
              <div className="mt-2 flex gap-2">
                <Btn
                  variant={mode === 'reject' ? 'danger' : 'primary'}
                  loading={busy}
                  disabled={text.trim().length < 3}
                  onClick={() => act(() => (mode === 'reject' ? rejectAccountRequest(r.id, { reason: text }) : requestAccountInfo(r.id, text)))}
                >
                  {mode === 'reject' ? 'Reject account' : 'Send request'}
                </Btn>
                <Btn variant="ghost" onClick={() => setMode(null)}>
                  Cancel
                </Btn>
              </div>
            </div>
          )}
          {actionError && <p className="text-sm text-danger">{actionError}</p>}
        </div>
      )}
    </div>
  )
}

export default function AccountRequests() {
  const [status, setStatus] = useState('waiting')
  const [q, setQ] = useState('')
  const [selected, setSelected] = useState(null)
  const load = useCallback(() => listAccountRequests({ status, q: q || undefined, page_size: 50 }), [status, q])
  const { data, error, loading, reload, refresh } = useAsync(load, [load])

  return (
    <div className="space-y-5">
      <PageHeader title="Account requests" subtitle="Doctors and nurses cannot see any patient until an administrator approves them." />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex rounded-xl border border-line bg-white p-1">
          {['waiting', 'approved', 'rejected'].map((s) => (
            <button key={s} type="button" onClick={() => { setStatus(s); setSelected(null) }}
              className={`rounded-lg px-3 py-1.5 text-sm font-semibold capitalize ${status === s ? 'bg-brand-700 text-white' : 'text-muted'}`}>
              {s} {data?.counts ? `(${data.counts[s]})` : ''}
            </button>
          ))}
        </div>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or email"
          className="h-10 w-64 rounded-xl border border-line bg-white px-3 text-sm outline-none focus:border-brand-600" />
      </div>

      <div className="grid gap-5 xl:grid-cols-5">
        <Card bodyClassName="p-0" className="xl:col-span-3">
          {loading && !data ? (
            <Spinner />
          ) : !data?.items.length ? (
            <div className="p-5"><EmptyState title={`No ${status} requests`} /></div>
          ) : (
            <ul className="divide-y divide-line/60">
              {data.items.map((r) => (
                <li key={r.id}>
                  <button type="button" onClick={() => setSelected(r.id)}
                    className={`flex w-full flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-left transition hover:bg-brand-50/60 ${selected === r.id ? 'bg-brand-50' : ''}`}>
                    <div>
                      <p className="font-semibold text-ink">{r.full_name}</p>
                      <p className="text-sm capitalize text-muted">{r.role} · {r.ward ?? '—'} · {r.licence}</p>
                    </div>
                    <div className="text-right">
                      <Badge className={r.checks_label === 'Licence not found' ? 'bg-red-100 text-red-800' : r.checks_passed === r.checks_total ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}>
                        {r.checks_label}
                      </Badge>
                      <p className="mt-1 text-xs text-muted">{fmtAgo(r.signed_up_at)}</p>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Review" className="xl:col-span-2">
          {selected ? <Review key={selected} id={selected} onDecided={refresh} /> : <p className="text-sm text-muted">Choose a request to review it.</p>}
        </Card>
      </div>
    </div>
  )
}
