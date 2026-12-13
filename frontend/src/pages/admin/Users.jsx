// All user accounts: search, filter by role/status, suspend or re-activate.
// An administrator cannot suspend or demote their own account (the server
// refuses it too).
// Belongs to: Module 10 Admin Panel (frontend side).

import { useCallback, useState } from 'react'
import { Badge, Btn, Card, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import useAsync from '../../hooks/useAsync.js'
import { errorMessage } from '../../services/authApi.js'
import { deleteUser, listUsers, updateUser } from '../../services/clinicalApi.js'
import { ROLE_LABEL } from '../../utils/format.js'

const STATUS_STYLE = {
  active: 'bg-emerald-100 text-emerald-800',
  suspended: 'bg-red-100 text-red-800',
  rejected: 'bg-red-100 text-red-800',
  pending_approval: 'bg-amber-100 text-amber-800',
  needs_info: 'bg-amber-100 text-amber-800',
  pending_verification: 'bg-slate-100 text-slate-700',
}

export default function Users() {
  const { user: me } = useAuth()
  const [role, setRole] = useState('')
  const [q, setQ] = useState('')
  const [error, setError] = useState('')
  const load = useCallback(() => listUsers({ role: role || undefined, q: q || undefined }), [role, q])
  const { data, setData, error: loadError, loading, reload } = useAsync(load, [load])

  async function setStatus(u, status) {
    setError('')
    try {
      const updated = await updateUser(u.id, { status })
      setData((list) => list.map((x) => (x.id === updated.id ? updated : x)))
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  async function remove(u) {
    if (!window.confirm(`Permanently delete ${u.full_name}? This removes the account and cannot be undone.`)) return
    setError('')
    try {
      await deleteUser(u.id)
      setData((list) => list.filter((x) => x.id !== u.id))
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Users" subtitle="Every account in the system." />
      <ErrorBanner onRetry={reload}>{loadError || error}</ErrorBanner>
      <div className="flex flex-wrap gap-3">
        <select value={role} onChange={(e) => setRole(e.target.value)} className="h-10 rounded-xl border border-line bg-white px-3 text-sm">
          <option value="">All roles</option>
          {Object.entries(ROLE_LABEL).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or email"
          className="h-10 w-64 rounded-xl border border-line bg-white px-3 text-sm outline-none focus:border-brand-600" />
      </div>
      <Card bodyClassName="p-0">
        {loading && !data ? (
          <Spinner />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-sm">
              <thead className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
                <tr>
                  <th className="px-5 py-3">Name</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3">Ward</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line/60">
                {data?.map((u) => (
                  <tr key={u.id}>
                    <td className="px-5 py-3">
                      <p className="font-semibold text-ink">{u.full_name}</p>
                      <p className="text-xs text-muted">{u.email}</p>
                    </td>
                    <td className="px-5 py-3">{ROLE_LABEL[u.role]}</td>
                    <td className="px-5 py-3 text-muted">{u.ward ?? '—'}</td>
                    <td className="px-5 py-3">
                      <Badge className={STATUS_STYLE[u.status]}>{u.status.replaceAll('_', ' ')}</Badge>
                    </td>
                    <td className="px-5 py-3 text-right">
                      <div className="flex justify-end gap-2">
                        {u.id !== me.id && u.status === 'active' && (
                          <Btn variant="secondary" onClick={() => setStatus(u, 'suspended')}>
                            Suspend
                          </Btn>
                        )}
                        {u.status === 'suspended' && <Btn onClick={() => setStatus(u, 'active')}>Re-activate</Btn>}
                        {u.id !== me.id && (
                          <Btn variant="danger" onClick={() => remove(u)}>
                            Delete
                          </Btn>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
