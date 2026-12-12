// Patient timeline: admission, risk milestones, alerts and what staff did
// about them, and manually entered readings, newest first - for shift
// handover and for reviewing a case afterwards.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import { fmtDateTime } from '../../utils/format.js'

const DOT = {
  admission: 'bg-brand-600',
  risk: 'bg-amber-500',
  alert: 'bg-red-600',
  alert_acknowledged: 'bg-blue-500',
  alert_escalated: 'bg-orange-500',
  alert_resolved: 'bg-emerald-600',
  manual_reading: 'bg-slate-500',
}

export default function Timeline({ events }) {
  if (!events?.length) return <p className="text-sm text-muted">Nothing recorded yet.</p>
  return (
    <ol className="relative space-y-4 border-l-2 border-line/70 pl-5">
      {events.map((e, i) => (
        <li key={`${e.type}-${e.at}-${i}`} className="relative">
          <span className={`absolute -left-[27px] top-1.5 size-3 rounded-full ring-4 ring-white ${DOT[e.type] ?? 'bg-slate-400'}`} />
          <p className="text-xs text-muted">{fmtDateTime(e.at)}</p>
          <p className="text-sm font-semibold text-ink">{e.title}</p>
          {e.detail && <p className="text-sm text-muted">{e.detail}</p>}
        </li>
      ))}
    </ol>
  )
}
