// "Why this alert": the reasoning trace attached to every alert - the
// readings that pushed the score up, the trends, qSOFA criteria, missing
// data, and which model produced the score.
// Belongs to: Module 5/8 (alert reasoning, frontend side).

import { fmtDateTime, pct } from '../../utils/format.js'

export default function ReasoningTrace({ trace }) {
  if (!trace) return null
  const { factors = [], trends = [], qsofa, news2, missing = [], model, window, medicines } = trace
  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-sm font-semibold text-ink">Readings that raised the score</h3>
        {factors.length === 0 ? (
          <p className="mt-2 text-sm text-muted">No single reading stands out; the score comes from trends.</p>
        ) : (
          <div className="mt-2 overflow-hidden rounded-xl border border-line/70">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-muted">
                <tr>
                  <th className="px-3 py-2">Reading</th>
                  <th className="px-3 py-2">Value</th>
                  <th className="hidden px-3 py-2 sm:table-cell">Why it matters</th>
                  <th className="px-3 py-2 text-right">Weight</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line/60">
                {factors.map((f, i) => (
                  <tr key={`${f.kind}-${i}`}>
                    <td className="px-3 py-2.5 font-medium text-ink">
                      {f.label}
                      <p className="text-xs font-normal text-muted sm:hidden">{f.reason}</p>
                    </td>
                    <td className="px-3 py-2.5 font-semibold text-red-700">{f.display}</td>
                    <td className="hidden px-3 py-2.5 text-muted sm:table-cell">{f.reason}</td>
                    <td className="px-3 py-2.5 text-right">
                      <span className="inline-block h-1.5 rounded-full bg-red-500 align-middle" style={{ width: `${Math.min(60, f.weight * 30)}px` }} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {trends.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-ink">Trends</h3>
          <ul className="mt-2 grid gap-2 sm:grid-cols-2">
            {trends.map((t, i) => (
              <li key={i} className="rounded-xl border border-orange-200 bg-orange-50/60 px-3 py-2 text-sm">
                <p className="font-semibold text-orange-800">{t.label}</p>
                <p className="text-orange-900/80">{t.detail}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {qsofa && (
          <div className="rounded-xl border border-line/70 p-3">
            <p className="text-sm font-semibold text-ink">
              qSOFA bedside rule: {qsofa.score}/3{' '}
              <span className={qsofa.score >= 2 ? 'text-red-700' : 'text-muted'}>
                ({qsofa.score >= 2 ? 'positive' : 'not yet positive'})
              </span>
            </p>
            <ul className="mt-2 space-y-1 text-sm">
              {qsofa.criteria.map((c) => (
                <li key={c.label} className="flex items-center gap-2">
                  <span className={`flex size-4 items-center justify-center rounded-full text-[10px] font-bold text-white ${c.met ? 'bg-red-600' : 'bg-slate-300'}`}>
                    {c.met ? '✓' : ''}
                  </span>
                  <span className={c.met ? 'text-ink' : 'text-muted'}>{c.label}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className="rounded-xl border border-line/70 p-3 text-sm">
          <p className="font-semibold text-ink">How this was scored</p>
          <dl className="mt-2 space-y-1 text-muted">
            <div className="flex justify-between gap-2"><dt>Model</dt><dd className="text-right text-ink">{model?.name === 'lstm' ? 'LSTM' : 'SALUS Early Warning Score'} v{model?.version}</dd></div>
            <div className="flex justify-between gap-2"><dt>Risk / threshold</dt><dd className="text-ink">{pct(trace.risk_score)} / {pct(trace.threshold)}</dd></div>
            <div className="flex justify-between gap-2"><dt>Confidence</dt><dd className="text-ink">{pct(trace.confidence)}</dd></div>
            <div className="flex justify-between gap-2"><dt>NEWS2</dt><dd className="text-ink">{news2}</dd></div>
            {window && (
              <div className="flex justify-between gap-2"><dt>Readings used</dt><dd className="text-right text-ink">{window.observations} since {fmtDateTime(window.start)}</dd></div>
            )}
          </dl>
          {missing.length > 0 && <p className="mt-2 text-xs text-amber-700">Not measured recently: {missing.join(', ')}</p>}
        </div>
      </div>

      {medicines && (
        <p className="rounded-xl bg-slate-50 px-3 py-2 text-xs text-muted">
          Medicines: {medicines.note}
        </p>
      )}
    </div>
  )
}
