// Buttons to act on an alert, shown according to role: nurses and doctors
// acknowledge, nurses escalate to the doctor, only doctors resolve (with a
// note of what was done). The server enforces the same rules.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { useState } from 'react'
import { Btn } from '../ui/Card.jsx'
import { acknowledgeAlert, escalateAlert, resolveAlert } from '../../services/clinicalApi.js'
import { errorMessage } from '../../services/authApi.js'

export default function AlertActions({ alert, role, onChange, compact = false }) {
  const [mode, setMode] = useState(null) // 'escalate' | 'resolve'
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  if (!alert || alert.status === 'resolved') return null

  async function run(kind, fn) {
    setBusy(kind)
    setError('')
    try {
      const updated = await fn()
      setMode(null)
      setNote('')
      onChange?.(updated)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy('')
    }
  }

  const canAck = alert.status === 'new'
  const canEscalate = role === 'nurse' && ['new', 'acknowledged'].includes(alert.status)
  const canResolve = role === 'doctor'

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {canAck && (
          <Btn variant="secondary" loading={busy === 'ack'} onClick={() => run('ack', () => acknowledgeAlert(alert.id))}>
            Acknowledge
          </Btn>
        )}
        {canEscalate && (
          <Btn variant="warning" onClick={() => setMode(mode === 'escalate' ? null : 'escalate')}>
            Escalate to doctor
          </Btn>
        )}
        {canResolve && (
          <Btn variant="primary" onClick={() => setMode(mode === 'resolve' ? null : 'resolve')}>
            {compact ? 'Resolve' : 'Record action & resolve'}
          </Btn>
        )}
      </div>

      {mode && (
        <div className="rounded-xl border border-line bg-slate-50 p-3">
          <label className="text-sm font-medium text-ink" htmlFor={`note-${alert.id}`}>
            {mode === 'escalate' ? 'Note for the doctor (optional)' : 'What was done? (required)'}
          </label>
          <textarea
            id={`note-${alert.id}`}
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15"
            placeholder={mode === 'escalate' ? 'e.g. Patient now confused, BP falling' : 'e.g. Blood cultures taken, IV antibiotics started'}
          />
          <div className="mt-2 flex gap-2">
            {mode === 'escalate' ? (
              <Btn variant="warning" loading={busy === 'esc'} onClick={() => run('esc', () => escalateAlert(alert.id, note))}>
                Send to doctor
              </Btn>
            ) : (
              <Btn loading={busy === 'res'} disabled={note.trim().length < 3} onClick={() => run('res', () => resolveAlert(alert.id, note))}>
                Resolve alert
              </Btn>
            )}
            <Btn variant="ghost" onClick={() => setMode(null)}>
              Cancel
            </Btn>
          </div>
        </div>
      )}
      {error && <p className="text-sm text-danger">{error}</p>}
    </div>
  )
}
