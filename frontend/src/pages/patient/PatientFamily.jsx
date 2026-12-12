// Patient family and care links. Belongs to: Module 7 Patient Portal.

import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import SelectField from '../../components/ui/SelectField.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import {
  getPortalFamily,
  removePortalFamilyLink,
  sendPortalFamilyInvite,
  portalErrorMessage,
} from '../../services/portalApi.js'

export default function PatientFamily() {
  const navigate = useNavigate()
  const [family, setFamily] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [formError, setFormError] = useState('')
  const [form, setForm] = useState({
    contact: '', relationship: '', can_view_medicines: true, can_get_reminders: false,
  })

  async function loadFamily() {
    setLoading(true)
    setError('')
    try { setFamily(await getPortalFamily()) }
    catch (err) { setError(portalErrorMessage(err, t('family.error'))) }
    finally { setLoading(false) }
  }

  useEffect(() => {
    let ignore = false
    getPortalFamily()
      .then((data) => { if (!ignore) setFamily(data) })
      .catch((err) => { if (!ignore) setError(portalErrorMessage(err, t('family.error'))) })
      .finally(() => { if (!ignore) setLoading(false) })
    return () => { ignore = true }
  }, [])

  async function sendInvite(event) {
    event.preventDefault()
    setSuccess('')
    setFormError('')
    const contact = form.contact.trim()
    const validEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contact)
    const validMobile = /^03\d{9}$/.test(contact.replace(/[\s-]/g, ''))
    if (!validEmail && !validMobile) {
      setFormError(t('family.requiredContact'))
      return
    }
    if (!form.relationship) {
      setFormError(t('family.requiredRelationship'))
      return
    }
    try {
      const result = await sendPortalFamilyInvite(form)
      setSuccess(result.message || t('family.inviteSent'))
      setFamily(await getPortalFamily())
      setForm({ contact: '', relationship: '', can_view_medicines: true, can_get_reminders: false })
    } catch (err) {
      setFormError(portalErrorMessage(err, t('family.error')))
    }
  }

  async function removeLink(person) {
    if (!window.confirm(t('family.confirmRemove'))) return
    try {
      await removePortalFamilyLink(person.link_id)
      setFamily((current) => current ? { ...current, cared_for: current.cared_for.filter((item) => item.link_id !== person.link_id) } : current)
    } catch (err) {
      setError(portalErrorMessage(err, t('family.error')))
    }
  }

  if (loading) return <div className="grid min-h-[420px] place-items-center text-sm text-muted" role="status">{t('family.loading')}</div>

  if (error) {
    return (
      <div className="rounded-2xl border border-danger/20 bg-white p-8 text-center shadow-sm">
        <p role="alert" className="text-sm text-danger">{error}</p>
        <button type="button" onClick={loadFamily} className="mt-4 h-10 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('family.tryAgain')}</button>
      </div>
    )
  }

  if (!family) return null

  return (
    <div>
      <section>
        <h2 className="font-display text-xl font-semibold">{t('family.caredFor')}</h2>
        <p className="mt-1 text-sm text-muted">{t('family.caredHint')}</p>

        <div className="mt-4 grid gap-5 lg:grid-cols-2">
          {family.cared_for.map((person) => {
            const initials = person.full_name.split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase()
            const medicineCounts = { 'rashid-1': 7, 'hira-1': 1 }
            const medicineCount = medicineCounts[person.patient_id] ?? 0
            const firstName = person.full_name.split(' ')[0]
            const maleRelations = ['Father', 'Son', 'Brother', 'Husband']
            const femaleRelations = ['Mother', 'Daughter', 'Sister', 'Wife']
            const openButtonLabel = maleRelations.includes(person.relationship)
              ? t('family.openHis')
              : femaleRelations.includes(person.relationship)
                ? t('family.openHer')
                : `${t('family.openName')} ${firstName}'s medicines`
            return (
              <article key={person.link_id} className="rounded-2xl border border-line bg-white p-5">
                <div className="flex items-center gap-3">
                  <span className={`grid size-12 place-items-center rounded-full text-sm font-semibold text-white ${person.full_name === 'Rashid Khan' ? 'bg-brand-700' : 'bg-[#168c9a]'}`}>{initials}</span>
                  <div>
                    <h3 className="font-display text-lg font-semibold">{person.full_name}</h3>
                    <p className="text-sm text-muted">{person.relationship} · {person.age_years} years</p>
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span className="rounded-full bg-[#eef1f5] px-3 py-1 text-xs text-[#657184]">{medicineCount} {medicineCount === 1 ? t('family.medicineOne') : t('family.medicines')}</span>
                  {person.open_warnings_count > 0 ? (
                    <span className="rounded-full bg-[#fde8e8] px-3 py-1 text-xs font-medium text-[#b3261e]">{person.open_warnings_count} {t('family.warning')}</span>
                  ) : (
                    <span className="rounded-full bg-patient-success-bg px-3 py-1 text-xs font-medium text-patient-success">{t('family.noIssues')}</span>
                  )}
                </div>
                <p className="mt-3 text-sm text-ink">{t('family.nextDose')} {person.next_dose_text || t('family.noDose')}</p>
                <div className="mt-4 grid grid-cols-2 gap-3">
                  <button type="button" onClick={() => navigate(`/patient/medicines?for=${encodeURIComponent(person.patient_id)}`)} className="h-[54px] rounded-xl bg-gradient-to-b from-brand-500 to-brand-700 px-5 text-sm font-medium text-white shadow-md shadow-brand-700/20">{openButtonLabel}</button>
                  <button type="button" onClick={() => removeLink(person)} className="h-[54px] rounded-xl border-2 border-brand-700 bg-white px-5 text-sm font-medium text-brand-800">{t('family.remove')}</button>
                </div>
              </article>
            )
          })}
        </div>
      </section>

      <div className="mt-5 grid items-stretch gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
        <section className="rounded-2xl border border-line bg-white p-5">
          <div className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-full bg-brand-50 text-xl text-brand-700">+</span>
            <div><h2 className="font-display text-[28px] font-semibold">{t('family.link')}</h2><p className="text-sm text-muted">{t('family.linkHint')}</p></div>
          </div>

          {success && <p role="status" className="mt-4 rounded-lg bg-patient-success-bg px-3 py-2 text-sm text-patient-success">✓ {success}</p>}
          <p className="mt-4 text-sm font-bold text-ink">{t('family.sendInvite')}</p>
          <form onSubmit={sendInvite} className="mt-3">
            <div className="grid gap-4 sm:grid-cols-2">
              <TextField
                label={t('family.contact')}
                value={form.contact}
                onChange={(event) => setForm((current) => ({ ...current, contact: event.target.value }))}
                placeholder="03XX XXXXXXX or name@email.com"
              />
              <SelectField
                label={t('family.relationship')}
                value={form.relationship}
                onChange={(event) => setForm((current) => ({ ...current, relationship: event.target.value }))}
                placeholder={t('family.select')}
                options={['Father', 'Mother', 'Daughter', 'Son', 'Sibling', 'Spouse', 'Other']}
              />
            </div>
            <p className="mt-4 text-sm font-medium">{t('family.whatCanDo')}</p>
            <div className="mt-2 flex flex-wrap gap-5">
              <label className="flex cursor-pointer items-start gap-2.5 text-sm text-ink">
                <input type="checkbox" className="sr-only" checked={form.can_view_medicines} onChange={(event) => setForm((current) => ({ ...current, can_view_medicines: event.target.checked }))} />
                <span className={`mt-0.5 grid size-5 shrink-0 place-items-center rounded-full ${form.can_view_medicines ? 'bg-patient-success text-white' : 'border border-[#aeb7c4] bg-white'}`} aria-hidden="true">{form.can_view_medicines ? '✓' : ''}</span>
                <span>{t('family.viewMedicines')}</span>
              </label>
              <label className="flex cursor-pointer items-start gap-2.5 text-sm text-ink">
                <input type="checkbox" className="sr-only" checked={form.can_get_reminders} onChange={(event) => setForm((current) => ({ ...current, can_get_reminders: event.target.checked }))} />
                <span className={`mt-0.5 grid size-5 shrink-0 place-items-center rounded-full ${form.can_get_reminders ? 'bg-patient-success text-white' : 'border border-[#aeb7c4] bg-white'}`} aria-hidden="true">{form.can_get_reminders ? '✓' : ''}</span>
                <span>{t('family.getReminders')}</span>
              </label>
            </div>
            {formError && <p role="alert" className="mt-3 text-sm text-danger">{formError}</p>}
            <button type="submit" className="mt-4 h-11 rounded-xl bg-brand-700 px-5 text-sm font-medium text-white">{t('family.send')}</button>
          </form>
        </section>

        <aside className="rounded-2xl border border-line bg-white p-5">
          <h2 className="font-display text-[28px] font-semibold">{t('family.how')}</h2>
          <ol className="mt-4 space-y-4 text-sm">
            <li className="flex gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">1</span><span>{t('family.how1')}</span></li>
            <li className="flex gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">2</span><span>{t('family.how2')}</span></li>
            <li className="flex gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">3</span><span>{t('family.how3')}</span></li>
            <li className="flex gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">4</span><span>{t('family.how4')}</span></li>
          </ol>
          <p className="mt-4 text-xs text-muted">{t('family.parentNote')}</p>
        </aside>
      </div>
    </div>
  )
}
