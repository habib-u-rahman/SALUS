// Patient medicine list. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import { listPortalMedicines, listPortalWarnings, portalErrorMessage } from '../../services/portalApi.js'

export default function PatientMedicines() {
  const navigate = useNavigate()
  const location = useLocation()
  const patientId = new URLSearchParams(location.search).get('for')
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
    return <div className="grid min-h-[420px] place-items-center text-sm text-muted" role="status">{t('medicines.loading')}</div>
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-danger/20 bg-white p-8 text-center shadow-sm">
        <p role="alert" className="text-sm text-danger">{error}</p>
        <button type="button" onClick={loadMedicines} className="mt-4 h-10 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('medicines.tryAgain')}</button>
      </div>
    )
  }

  return (
    <div>
      {patientId && (
        <div className="mb-5 rounded-xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm text-brand-800">
          {t('family.viewing')} {patientId === 'rashid-1' ? 'Rashid Khan' : 'Hira Khan'} {t('nav.medicines')}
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
        <button type="button" onClick={() => navigate('/patient/add-medicine')} className="h-11 shrink-0 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white shadow-sm hover:bg-brand-800">
          + {t('medicines.add')}
        </button>
      </div>

      {filtered.length === 0 ? (
        <div className="mt-5 rounded-2xl border border-line bg-white p-10 text-center text-sm text-muted">
          {t('medicines.empty')}
        </div>
      ) : (
        <div className="mt-5 overflow-hidden rounded-xl border border-line bg-white">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="h-12 border-b border-[#e2e7ef] bg-[#f3f5f9] text-[13px] font-medium uppercase tracking-[0.04em] text-[#6f7c8f]">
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
                          <span className="rounded-full border border-[#f4b35a]/40 bg-[#fff0d7] px-3 py-1 text-xs font-medium text-[#b45d00]">{t('medicines.checkDoctor')}</span>
                        ) : (
                          <span className="rounded-full border border-patient-success/20 bg-patient-success-bg px-3 py-1 text-xs font-medium text-patient-success">{t('medicines.noIssues')}</span>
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
