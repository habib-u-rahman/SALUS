// Runtime settings: the sepsis alert threshold, the quiet period after an
// alert is resolved, and the demo generator's default speed. Changes apply at once,
// without any code change or restart, and are written to the audit log.
// Belongs to: Module 10 Admin Panel (frontend side).

import { useCallback, useState } from 'react'
import { Btn, Card, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Card.jsx'
import useAsync from '../../hooks/useAsync.js'
import { errorMessage } from '../../services/authApi.js'
import { getSettings, updateSetting } from '../../services/clinicalApi.js'
import { fmtDateTime } from '../../utils/format.js'

function SettingCard({ setting, onSaved }) {
  const [value, setValue] = useState(setting.value)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const isThreshold = setting.key === 'sepsis_alert_threshold'
  const step = setting.type === 'int' ? 1 : isThreshold ? 0.01 : 1
  const changed = Number(value) !== setting.value

  async function save() {
    setSaving(true)
    setError('')
    try {
      onSaved(await updateSetting(setting.key, Number(value)))
      setSaved(true)
      setTimeout(() => setSaved(false), 2500)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card title={setting.label}>
      <p className="text-sm text-muted">{setting.description}</p>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        <input
          type="range"
          min={setting.min}
          max={setting.max}
          step={step}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          className="w-full max-w-md accent-brand-700"
        />
        <span className="min-w-20 font-display text-2xl font-bold text-ink">
          {isThreshold ? `${Math.round(Number(value) * 100)}%` : Number(value)}
          {setting.key === 'generator_default_speed' ? '×' : ''}
        </span>
        <Btn disabled={!changed} loading={saving} onClick={save}>
          Save
        </Btn>
        {saved && <span className="text-sm font-medium text-emerald-700">Saved - in effect now</span>}
      </div>
      {isThreshold && (
        <p className="mt-3 text-xs text-muted">
          Lower = earlier warnings but more alerts. Higher = fewer alerts but later. Default {Math.round(setting.default * 100)}%.
        </p>
      )}
      <p className="mt-2 text-xs text-muted">
        {setting.updated_at ? `Last changed ${fmtDateTime(setting.updated_at)} by ${setting.updated_by ?? 'unknown'}` : 'Using the default value'}
      </p>
      {error && <p className="mt-2 text-sm text-danger">{error}</p>}
    </Card>
  )
}

export default function AlertSettings() {
  const load = useCallback(() => getSettings(), [])
  const { data, setData, error, loading, reload } = useAsync(load, [load])
  if (loading && !data) return <Spinner />
  return (
    <div className="space-y-5">
      <PageHeader title="Alert settings" subtitle="Hospital policy is set here by the administrator, not in code." />
      <ErrorBanner onRetry={reload}>{error}</ErrorBanner>
      <div className="grid gap-5">
        {data?.map((s) => (
          <SettingCard key={s.key} setting={s} onSaved={(u) => setData((all) => all.map((x) => (x.key === u.key ? u : x)))} />
        ))}
      </div>
    </div>
  )
}
