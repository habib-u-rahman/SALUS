// Charts for the patient screen: risk score over time against the alert
// threshold (with qSOFA marked), and one small chart per vital sign or lab
// with its normal range shaded.
// Belongs to: Module 8 Doctor & Nurse Dashboard (frontend side).

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { fmtDateTime, fmtTime, fmtValue, isAbnormal, pct } from '../../utils/format.js'

const tick = { fontSize: 11, fill: '#5b6577' }

// Five evenly spaced time ticks; several readings can share a timestamp,
// so ticks are not taken from the data points themselves.
function timeTicks(data, count = 5) {
  if (!data.length) return []
  const lo = data[0].t
  const hi = data[data.length - 1].t
  if (hi === lo) return [lo]
  return Array.from({ length: count }, (_, i) => Math.round(lo + ((hi - lo) * i) / (count - 1)))
}

export function RiskChart({ history, threshold = 0.75, height = 240 }) {
  const data = history.map((p) => ({
    t: new Date(p.scored_at).getTime(),
    risk: p.risk_score,
    qsofa: p.qsofa_score >= 2 ? p.risk_score : null,
    news2: p.news2_score,
  }))
  if (!data.length) return <p className="py-8 text-center text-sm text-muted">No risk scores yet.</p>
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 10, right: 12, bottom: 0, left: -12 }}>
        <defs>
          <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#dc2626" stopOpacity={0.25} />
            <stop offset="100%" stopColor="#1f5fbf" stopOpacity={0.04} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#eef1f6" vertical={false} />
        <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} ticks={timeTicks(data)} tickFormatter={fmtTime} tick={tick} />
        <YAxis domain={[0, 1]} tickFormatter={(v) => `${Math.round(v * 100)}%`} tick={tick} width={48} />
        <ReferenceArea y1={threshold} y2={1} fill="#fee2e2" fillOpacity={0.5} />
        <ReferenceLine
          y={threshold}
          stroke="#b91c1c"
          strokeDasharray="5 4"
          label={{ value: `Alert threshold ${pct(threshold)}`, position: 'insideTopLeft', fontSize: 11, fill: '#b91c1c' }}
        />
        <Tooltip
          labelFormatter={(t) => fmtDateTime(new Date(t).toISOString())}
          formatter={(v, name) => (name === 'risk' ? [pct(v, 1), 'Sepsis risk'] : name === 'qsofa' ? [pct(v, 1), 'qSOFA positive'] : [v, name])}
        />
        <Area type="monotone" dataKey="risk" stroke="#1a4fa3" strokeWidth={2.5} fill="url(#riskFill)" isAnimationActive={false} />
        <Line dataKey="qsofa" stroke="none" dot={{ r: 3.5, fill: '#7c3aed', stroke: '#fff' }} isAnimationActive={false} legendType="none" />
      </ComposedChart>
    </ResponsiveContainer>
  )
}

export function VitalChart({ series, height = 120 }) {
  const data = series.points.map((p) => ({ t: new Date(p.t).getTime(), v: p.v }))
  const last = series.points.at(-1)
  const values = data.map((d) => d.v)
  const lo = Math.min(series.normal_low, ...values)
  const hi = Math.max(series.normal_high, ...values)
  const pad = (hi - lo) * 0.15 || 1
  const abnormal = last && isAbnormal(series.kind, last.v)
  return (
    <div className="rounded-xl border border-line/70 bg-white p-3">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs font-semibold text-muted">{series.label}</span>
        <span className={`font-display text-lg font-bold ${abnormal ? 'text-red-600' : 'text-ink'}`}>
          {last ? fmtValue(series.kind, last.v) : '—'}
          <span className="ml-1 text-xs font-medium text-muted">{series.unit}</span>
        </span>
      </div>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 6, right: 4, bottom: 0, left: 0 }}>
          <ReferenceArea y1={series.normal_low} y2={series.normal_high} fill="#dcfce7" fillOpacity={0.55} />
          <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} ticks={timeTicks(data, 3)} tickFormatter={fmtTime} tick={tick} />
          <YAxis domain={[Math.floor(lo - pad), Math.ceil(hi + pad)]} tick={tick} width={34} allowDecimals={false} />
          <Tooltip
            labelFormatter={(t) => fmtDateTime(new Date(t).toISOString())}
            formatter={(v) => [`${fmtValue(series.kind, v)} ${series.unit}`, series.label]}
          />
          <Line type="monotone" dataKey="v" stroke={abnormal ? '#dc2626' : '#1f5fbf'} strokeWidth={2} dot={data.length < 20} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
