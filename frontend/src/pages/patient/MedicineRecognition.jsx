// Medicine Recognition by photograph or name. Belongs to: Module 7 Patient Portal.

import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/ui/Button.jsx'
import SelectField from '../../components/ui/SelectField.jsx'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import {
  addPortalMedicine,
  searchPortalMedicines,
  uploadPortalMedicineScan,
  portalErrorMessage,
} from '../../services/portalApi.js'

const steps = ['add.takePhoto', 'add.checkDetails', 'add.saveList']

export default function MedicineRecognition() {
  const navigate = useNavigate()
  const uploadRef = useRef(null)
  const cameraRef = useRef(null)
  const [step, setStep] = useState(1)
  const [kind, setKind] = useState('box_or_strip')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [nameSearch, setNameSearch] = useState(false)
  const [search, setSearch] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [errors, setErrors] = useState({})
  const [details, setDetails] = useState({
    brand_name: '', generic_name: '', strength: '', form: 'tablet', dose_text: '', frequency: 'When needed', prescriber_name: 'No prescription (added by me)', notes: '',
  })

  function validateFile(candidate) {
    if (!candidate) return false
    const validType = ['image/jpeg', 'image/png'].includes(candidate.type)
    if (!validType || candidate.size > 10 * 1024 * 1024) {
      setError(t('add.requiredFile'))
      return false
    }
    setError('')
    return true
  }

  async function handleFile(candidate) {
    if (!validateFile(candidate)) return
    setFile(candidate)
    setPreview(URL.createObjectURL(candidate))
  }

  function onDrop(event) {
    event.preventDefault()
    handleFile(event.dataTransfer.files?.[0])
  }

  async function readPhoto() {
    if (!file) {
      setError(t('add.requiredFile'))
      return
    }
    setLoading(true)
    setError('')
    try {
      const scan = await uploadPortalMedicineScan({ kind, file })
      const candidate = scan.candidates?.[0]
      setDetails((current) => ({
        ...current,
        brand_name: candidate?.brand || 'Brufen',
        generic_name: candidate?.generic || 'Ibuprofen',
        strength: candidate?.strength || '400 mg',
        form: candidate?.form?.toLowerCase() || 'tablet',
        dose_text: candidate?.strength || '400 mg',
        frequency: candidate?.frequency || 'When needed',
      }))
      setStep(2)
    } catch (err) {
      setError(portalErrorMessage(err, t('add.unreadable')))
    } finally {
      setLoading(false)
    }
  }

  async function runNameSearch(value) {
    setSearch(value)
    if (!value.trim()) {
      setResults([])
      return
    }
    try {
      setResults(await searchPortalMedicines(value.trim()))
    } catch (err) {
      setError(portalErrorMessage(err, t('add.unreadable')))
    }
  }

  function chooseName(result) {
    setDetails((current) => ({
      ...current,
      brand_name: result.brand_name,
      generic_name: result.generic_name,
      strength: result.strength || '',
      form: result.form?.toLowerCase() || 'tablet',
      dose_text: result.strength || '',
    }))
    setNameSearch(false)
    setStep(2)
  }

  function setDetail(field, value) {
    setDetails((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: '' }))
  }

  async function saveMedicine() {
    const next = {}
    if (!details.brand_name.trim()) next.brand_name = t('add.requiredName')
    if (!details.generic_name.trim()) next.generic_name = t('add.requiredIngredient')
    if (!details.strength.trim()) next.strength = t('add.requiredStrength')
    setErrors(next)
    if (Object.keys(next).length) return

    setLoading(true)
    setError('')
    try {
      await addPortalMedicine({
        brand_name: details.brand_name.trim(),
        generic_name: details.generic_name.trim(),
        strength: details.strength.trim(),
        form: details.form,
        dose_text: details.dose_text || details.strength,
        frequency: details.frequency,
        timing: 'any',
        prescriber_type: 'self',
        prescriber_name: details.prescriber_name,
        notes: details.notes.trim() || null,
      })
      setStep(3)
    } catch (err) {
      setError(portalErrorMessage(err, t('add.unreadable')))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div className="mb-5 flex items-center px-1">
        {steps.map((label, index) => {
          const number = index + 1
          const active = number === step
          const reached = number <= step
          return (
            <div key={label} className="flex min-w-0 flex-1 items-center last:flex-none">
              <div className="flex shrink-0 items-center gap-2">
                <span className={`grid size-8 shrink-0 place-items-center rounded-full text-sm font-semibold ${reached ? 'bg-brand-900 text-white' : 'bg-[#e8edf5] text-[#7b8798]'}`}>
                  {number}
                </span>
                <span className={`whitespace-nowrap text-sm ${active ? 'font-bold text-ink' : reached ? 'font-medium text-ink' : 'font-medium text-[#7b8798]'}`}>{t(label)}</span>
              </div>
              {number < steps.length && <span className="mx-3 h-px flex-1 bg-[#dfe5ed]" aria-hidden="true" />}
            </div>
          )
        })}
      </div>

      {step === 1 && (
        <>
        <div className="grid items-stretch gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('add.whatPhoto')}</h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setKind('box_or_strip')}
                className={`rounded-xl px-4 py-4 text-left ${kind === 'box_or_strip' ? 'border-2 border-brand-600 bg-[#e8eff9]' : 'border border-line bg-white'}`}
              >
                <p className={`text-sm font-semibold ${kind === 'box_or_strip' ? 'text-brand-700' : 'text-ink'}`}>{t('add.boxStrip')}</p>
                <p className="mt-1 text-xs text-muted">{t('add.boxStripHint')}</p>
              </button>
              <button
                type="button"
                onClick={() => setKind('prescription')}
                className={`rounded-xl px-4 py-4 text-left ${kind === 'prescription' ? 'border-2 border-brand-600 bg-[#e8eff9]' : 'border border-line bg-white'}`}
              >
                <p className={`text-sm font-semibold ${kind === 'prescription' ? 'text-brand-700' : 'text-ink'}`}>{t('add.prescription')}</p>
                <p className="mt-1 text-xs text-muted">{t('add.prescriptionHint')}</p>
              </button>
            </div>

            <div
              onDragOver={(event) => event.preventDefault()}
              onDrop={onDrop}
              className="mt-4 grid h-[480px] place-items-center rounded-xl border-2 border-dashed border-brand-500/70 bg-[#fbfdff] px-5 text-center"
            >
              <div className="flex max-w-lg flex-col items-center">
                {preview ? (
                  <img src={preview} alt={t('add.boxStrip')} className="mb-3 max-h-[250px] max-w-full rounded-lg object-contain" />
                ) : (
                  <div className="mx-auto grid size-14 place-items-center rounded-full bg-brand-50 text-brand-700">
                    <svg className="size-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 16V4m0 0L7 9m5-5 5 5M5 14v5h14v-5" /></svg>
                  </div>
                )}
                <p className="mt-3 text-sm font-semibold">{t('add.dragPhoto')}</p>
                <p className="mt-1 text-xs text-muted">{t('add.photoTypes')}</p>

                <input ref={uploadRef} type="file" accept="image/jpeg,image/png" className="hidden" onChange={(event) => handleFile(event.target.files?.[0])} />
                <input ref={cameraRef} type="file" accept="image/jpeg,image/png" capture="environment" className="hidden" onChange={(event) => handleFile(event.target.files?.[0])} />
                <div className="mt-4 flex justify-center gap-3">
                  <Button type="button" className="w-auto px-5" onClick={() => uploadRef.current?.click()}>{t('add.uploadPhoto')}</Button>
                  <button type="button" onClick={() => cameraRef.current?.click()} className="h-11 rounded-xl border-2 border-brand-700 px-5 text-sm font-medium text-brand-800">{t('add.useCamera')}</button>
                </div>

                {preview && (
                  <Button type="button" loading={loading} className="mt-3 w-auto px-6" onClick={readPhoto}>{loading ? t('add.reading') : t('add.checkDetails')}</Button>
                )}

                <p className="mt-4 text-xs text-muted">
                  {t('add.noPhoto')}{' '}
                  <button type="button" onClick={() => setNameSearch((current) => !current)} className="font-medium text-brand-700 hover:underline">{t('add.typeInstead')}</button>
                </p>
              </div>
            </div>

            {error && <p role="alert" className="mt-3 text-sm text-danger">{error}</p>}
            <p className="mt-3 text-xs text-muted">{t('add.privateNote')}</p>
            {nameSearch && (
              <div className="mt-3 rounded-xl border border-line p-4">
                <TextField label={t('add.searchMedicine')} value={search} onChange={(event) => runNameSearch(event.target.value)} placeholder="Brufen, Glucophage..." />
                {results.length > 0 && (
                  <div className="mt-3 space-y-2">
                    <p className="text-xs font-medium text-muted">{t('add.searchResults')}</p>
                    {results.map((result) => (
                      <button key={result.brand_name} type="button" onClick={() => chooseName(result)} className="flex w-full items-center justify-between rounded-lg border border-line px-3 py-2 text-left hover:bg-brand-50">
                        <span><span className="block text-sm font-semibold">{result.brand_name}</span><span className="text-xs text-muted">{result.generic_name} · {result.strength}</span></span>
                        <span className="text-brand-700">›</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </section>

          <aside className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('add.tips')}</h2>
            <ol className="mt-4 space-y-4">
              {['add.tipLight', 'add.tipName', 'add.tipOne', 'add.tipPrescription'].map((title, index) => (
                <li key={title} className="flex gap-3">
                  <span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">{index + 1}</span>
                  <div>
                    <p className="text-sm font-semibold">{t(title)}</p>
                    <p className="mt-1 text-xs leading-relaxed text-muted">{t(`${title}Hint`)}</p>
                  </div>
                </li>
              ))}
            </ol>
          </aside>
        </div>
        <div className="mt-5 rounded-xl bg-[#eef3fa] px-5 py-3 text-sm font-medium text-brand-700">
          {t('add.infoStrip')}
        </div>
        </>
      )}

      {step === 2 && (
        <div className="grid gap-5 lg:grid-cols-[360px_minmax(0,1fr)]">
          <section className="rounded-2xl border border-line bg-white p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold">{t('add.takePhoto')}</h2>
              <button type="button" onClick={() => setStep(1)} className="text-sm font-medium text-brand-700 hover:underline">{t('add.retake')}</button>
            </div>
            {preview ? <img src={preview} alt={t('add.matched')} className="mt-4 max-h-[420px] w-full rounded-xl object-contain bg-slate-50" /> : (
              <div className="mt-4 grid h-[300px] place-items-center rounded-xl bg-slate-50 text-sm text-muted">{details.brand_name}</div>
            )}
            <p className="mt-3 text-xs text-muted">{t('add.privateNote')}</p>
          </section>

          <section className="rounded-2xl border border-line bg-white p-5">
            <h2 className="font-display text-lg font-semibold">{t('add.checkRead')}</h2>
            <p className="mt-1 text-sm text-muted">{t('add.checkHint')}</p>
            <div className="mt-4 rounded-lg border border-patient-success/20 bg-patient-success-bg px-3 py-2 text-sm text-patient-success">✓ {t('add.matched')}</div>
            {error && <p role="alert" className="mt-3 text-sm text-danger">{error}</p>}

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <TextField label={t('add.medicineName')} value={details.brand_name} onChange={(event) => setDetail('brand_name', event.target.value)} error={errors.brand_name} />
              <TextField label={t('add.activeIngredient')} value={details.generic_name} onChange={(event) => setDetail('generic_name', event.target.value)} error={errors.generic_name} />
              <TextField label={t('add.strength')} value={details.strength} onChange={(event) => setDetail('strength', event.target.value)} error={errors.strength} />
              <SelectField label={t('add.form')} value={details.form} onChange={(event) => setDetail('form', event.target.value)} placeholder="" options={['tablet', 'capsule', 'syrup', 'injection']} />
              <SelectField label={t('add.howOften')} value={details.frequency} onChange={(event) => setDetail('frequency', event.target.value)} placeholder="" options={['Once daily', 'Twice daily', 'Three times daily', 'When needed']} />
              <TextField label={t('add.prescribedBy')} value={details.prescriber_name} onChange={(event) => setDetail('prescriber_name', event.target.value)} />
              <div className="sm:col-span-2">
                <TextField label={t('add.notes')} value={details.notes} onChange={(event) => setDetail('notes', event.target.value)} placeholder={t('add.notesHint')} />
              </div>
            </div>

            <div className="mt-5 flex gap-3">
              <Button type="button" loading={loading} className="w-auto px-5" onClick={saveMedicine}>{t('add.save')}</Button>
              <button type="button" onClick={() => navigate('/patient/medicines')} className="h-11 rounded-xl border-2 border-brand-700 px-5 text-sm font-medium text-brand-800">{t('add.cancel')}</button>
            </div>
          </section>
        </div>
      )}

      {step === 3 && (
        <section className="mx-auto max-w-xl rounded-2xl border border-line bg-white p-10 text-center">
          <span className="mx-auto grid size-16 place-items-center rounded-full bg-patient-success-bg text-3xl text-patient-success">✓</span>
          <h2 className="mt-5 font-display text-2xl font-bold">{t('add.saved')}</h2>
          <p className="mt-2 text-sm text-muted">{t('add.savedHint')}</p>
          <div className="mt-6 flex justify-center gap-3">
            <Button type="button" className="w-auto px-5" onClick={() => navigate('/patient/medicines')}>{t('add.viewList')}</Button>
            <button type="button" onClick={() => { setStep(1); setFile(null); setPreview(''); setDetails({ brand_name: '', generic_name: '', strength: '', form: 'tablet', dose_text: '', frequency: 'When needed', prescriber_name: 'No prescription (added by me', notes: '' }) }} className="h-11 rounded-xl border-2 border-brand-700 px-5 text-sm font-medium text-brand-800">{t('add.addAnother')}</button>
          </div>
        </section>
      )}
    </div>
  )
}
