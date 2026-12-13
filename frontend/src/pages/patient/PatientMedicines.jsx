// Patient medicine list. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Badge, Btn, Card, EmptyState, ErrorBanner, Spinner } from '../../components/ui/Card.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import { listPortalMedicines, listPortalWarnings, portalErrorMessage } from '../../services/portalApi.js'

export default function PatientMedicines() {
  const navigate = useNavigate()
  const location = useLocation()
  const searchParams = new URLSearchParams(location.search)
  const patientId = searchParams.get('for')
  const viewingName = searchParams.get('name')
  const [medicines, setMedicines] = useState([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadMedicines() {
    setLoading(true)
    setError('')
    try {
      setMedicines(await listPortalMedicines({ patientId }))
    } catch (err) {
      setError(portalErrorMessage(err, t('medicines.error')))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let ignore = false
    listPortalMedicines({ patientId })
      .then((data) => { if (!ignore) setMedicines(data) })
      .catch((err) => { if (!ignore) setError(portalErrorMessage(err, t('medicines.error'))) })
      .finally(() => { if (!ignore) setLoading(false) })
    return () => { ignore = true }
  }, [patientId])

  async function openMedicineWarning(medicine) {
    if (medicine.safety !== 'check_with_doctor') return
    try {
      const warnings = await listPortalWarnings(patientId)
      const warning = warnings.find((item) =>
        item.medicine_a?.id === medicine.id || item.medicine_b?.id === medicine.id,
      )
      navigate(`/patient/warnings/${warning?.id || 'warning-1'}`)
    } catch {
      navigate('/patient/warnings/warning-1')
    }
  }

  const filtered = medicines.filter((medicine) => {
    const searchable = `${medicine.brand_name} ${medicine.display_name} ${medicine.prescribed_by}`.toLowerCase()
    return searchable.includes(query.trim().toLowerCase())
  })

  if (loading) {
    return <Spinner label={t('medicines.loading')} />
  }

  if (error) {
    return (
      <Card>
        <ErrorBanner onRetry={loadMedicines}>{error}</ErrorBanner>
      </Card>
    )
  }

  return (
    <div>
      {patientId && (
        <div className="mb-5 rounded-xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm text-brand-800">
          {t('family.viewing')} {viewingName || ''} {t('nav.medicines')}
        </div>
      )}

      <div className="flex items-center justify-between gap-4">
        <TextField
          label=""
          aria-label={t('medicines.searchPlaceholder')}
          placeholder={t('medicines.searchPlaceholder')}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          className="[&>div:first-child]:hidden w-[440px] max-w-full"
        />
        <Btn type="button" onClick={() => navigate('/patient/add-medicine')} className="h-11 shrink-0">
          + {t('medicines.add')}
        </Btn>
      </div>

      {filtered.length === 0 ? (
        <div className="mt-5">
          <EmptyState title={t('medicines.empty')} />
        </div>
      ) : (
        <div className="mt-5 overflow-hidden rounded-xl border border-line bg-white">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="h-12 border-b border-line bg-patient-surface text-[13px] font-medium uppercase tracking-[0.04em] text-muted">
                  <th className="px-5">{t('medicines.medicine')}</th>
                  <th className="px-5">{t('medicines.dose')}</th>
                  <th className="px-5">{t('medicines.howOften')}</th>
                  <th className="px-5">{t('medicines.prescribedBy')}</th>
                  <th className="px-5">{t('medicines.safety')}</th>
                  <th className="w-12 px-3"><span className="sr-only">Open</span></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((medicine) => {
                  const needsReview = medicine.safety === 'check_with_doctor'
                  return (
                    <tr
                      key={medicine.id}
                      onClick={() => openMedicineWarning(medicine)}
                      onKeyDown={(event) => {
                        if ((event.key === 'Enter' || event.key === ' ') && needsReview) openMedicineWarning(medicine)
                      }}
                      tabIndex={needsReview ? 0 : -1}
                      role={needsReview ? 'link' : undefined}
                      className={`h-[68px] border-b border-line last:border-b-0 ${needsReview ? 'cursor-pointer bg-patient-warning-bg/70 hover:bg-patient-warning-bg' : 'bg-white hover:bg-slate-50'}`}
                    >
                      <td className="px-5">
                        <p className="text-sm font-semibold text-ink">{medicine.brand_name}</p>
                        <p className="mt-0.5 text-xs text-muted">{medicine.display_name}</p>
                      </td>
                      <td className="px-5 text-sm text-ink">{medicine.dose_text}</td>
                      <td className="px-5 text-sm text-ink">{medicine.how_often}</td>
                      <td className="px-5 text-sm text-ink">{medicine.prescribed_by}</td>
                      <td className="px-5">
                        {needsReview ? (
                          <Badge className="border border-patient-warning/40 bg-patient-warning-bg text-patient-warning">{t('medicines.checkDoctor')}</Badge>
                        ) : (
                          <Badge className="border border-patient-success/20 bg-patient-success-bg text-patient-success">{t('medicines.noIssues')}</Badge>
                        )}
                      </td>
                      <td className="px-3 text-lg text-muted">›</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {filtered.length > 0 && (
        <p className="mt-4 text-xs text-muted">{t('medicines.footer')}</p>
      )}
    </div>
  )
}
