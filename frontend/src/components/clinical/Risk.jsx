// Risk score displays: a coloured chip, a large meter with the alert
// threshold marked, and the 1-hour change arrow.
// Belongs to: Module 2 Sepsis Prediction / Module 8 Dashboard (frontend side).

import { RISK_STYLES, pct, riskLevel } from '../../utils/format.js'

export function RiskChip({ score, threshold }) {
  const level = riskLevel(score, threshold)
  const s = RISK_STYLES[level]
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-bold ${s.chip}`}>
      <span className={`size-1.5 rounded-full ${s.bar}`} />
      {score == null ? s.label : `${pct(score)} · ${s.label}`}
    </span>
  )
}

export function RiskChange({ change }) {
  if (change == null || Math.abs(change) < 0.01) return <span className="text-xs text-muted">steady</span>
  const up = change > 0
  return (
    <span className={`text-xs font-semibold ${up ? 'text-red-600' : 'text-emerald-600'}`}>
      {up ? '▲' : '▼'} {pct(Math.abs(change))} in 1 h
    </span>
  )
}

export function RiskMeter({ score, threshold = 0.75, confidence, size = 'lg' }) {
  const level = riskLevel(score, threshold)
  const s = RISK_STYLES[level]
  return (
    <div>
      <div className="flex items-baseline gap-2">
        <span className={`font-display font-bold ${size === 'lg' ? 'text-5xl' : 'text-3xl'} ${s.text}`}>
          {score == null ? '—' : pct(score)}
        </span>
        <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${s.chip}`}>{s.label}</span>
      </div>
      <div className="relative mt-3 h-2.5 rounded-full bg-slate-100">
        <div className={`h-2.5 rounded-full ${s.bar} transition-all duration-700`} style={{ width: `${(score ?? 0) * 100}%` }} />
        <div
          className="absolute -top-1 h-4.5 w-0.5 bg-ink"
          style={{ left: `${threshold * 100}%` }}
          title={`Alert threshold ${pct(threshold)}`}
        />
      </div>
      <div className="mt-1.5 flex justify-between text-xs text-muted">
        <span>Alert threshold {pct(threshold)}</span>
        {confidence != null && <span>Confidence {pct(confidence)}</span>}
      </div>
    </div>
  )
}
