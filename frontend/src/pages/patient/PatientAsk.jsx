// Ask SALUS chat page. Belongs to: Module 7 Patient Portal.

import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import TextField from '../../components/ui/TextField.jsx'
import { t } from '../../i18n/index.js'
import { askSalus, portalErrorMessage } from '../../services/portalApi.js'

const suggestions = ['ask.suggestion1', 'ask.suggestion2', 'ask.suggestion3', 'ask.suggestion4']

export default function PatientAsk() {
  const location = useLocation()
  const prefill = location.state?.question || ''
  const [question, setQuestion] = useState(prefill)
  const [language, setLanguage] = useState('English')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [messages, setMessages] = useState([
    { role: 'user', text: 'Can I take Glucophage with food?' },
    { role: 'assistant', text: 'Yes. Glucophage (metformin) is best taken with meals or just after eating. This helps prevent an upset stomach. Keep taking it the way Dr. Imran Qureshi prescribed: 500 mg twice a day.', sources: ['Glucophage label (DailyMed)', 'Your medicine list'] },
    { role: 'user', text: 'Is it okay to take Panadol for a headache?' },
    { role: 'assistant', text: 'Panadol (paracetamol) does not interact with any of your current medicines. Do not take more than 8 tablets of 500 mg in 24 hours. If the headache lasts more than 3 days, see your doctor.', sources: ['Paracetamol label (DailyMed)', 'Interaction check (RxNav)'] },
  ])
  const endRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  async function sendQuestion(textOverride) {
    const text = String(textOverride ?? question).trim()
    if (!text) {
      inputRef.current?.focus()
      return
    }
    if (sending) return
    setError('')
    setMessages((current) => [...current, { role: 'user', text }])
    setQuestion('')
    setSending(true)
    try {
      const answer = await askSalus(text)
      setMessages((current) => [...current, {
        role: 'assistant',
        text: answer,
        sources: ['Your medicine list', 'Official drug label'],
      }])
    } catch (err) {
      setError(portalErrorMessage(err, t('ask.placeholder')))
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
      <section className="flex min-h-[560px] flex-col overflow-hidden rounded-2xl border border-line bg-white">
        <header className="px-5 pt-5">
          <h2 className="font-display text-xl font-semibold">{t('ask.questionsTitle')}</h2>
          <p className="mt-1 text-sm text-muted">{t('ask.questionsSubtitle')}</p>
        </header>
        <div className="max-h-[470px] flex-1 space-y-4 overflow-y-auto p-5">
          {messages.map((message, index) => (
            <div key={`${message.role}-${index}`} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {message.role === 'assistant' && (
                <span className="relative mr-3 grid size-8 shrink-0 place-items-center rounded-full bg-brand-900 text-white" aria-hidden="true">
                  <svg viewBox="0 0 24 28" className="size-5" fill="currentColor">
                    <path d="M12 0 1 4v9c0 7.2 4.6 12.6 11 15 6.4-2.4 11-7.8 11-15V4z" />
                  </svg>
                  <svg viewBox="0 0 18 10" className="absolute size-3.5" fill="none" stroke="#153f85" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M1 5h3l1.6-3 2.8 6L10.2 5H17" />
                  </svg>
                </span>
              )}
              <div className={`max-w-[78%] ${message.role === 'user' ? 'rounded-2xl rounded-br-md bg-brand-700 px-4 py-3 text-sm text-white' : 'rounded-2xl rounded-bl-md bg-[#f1f5f9] px-4 py-3 text-sm text-ink'}`}>
                <p className="leading-relaxed">{message.text}</p>
                {message.role === 'assistant' && message.sources && (
                  <p className="mt-2 text-xs text-muted">{t('ask.source')} {message.sources.join(' · ')}</p>
                )}
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex justify-start">
              <span className="mr-3 grid size-8 shrink-0 place-items-center rounded-full bg-brand-900 text-white">•••</span>
              <div className="rounded-2xl rounded-bl-md bg-[#f1f5f9] px-4 py-3 text-sm text-muted">…</div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {error && <p role="alert" className="px-5 pb-2 text-sm text-danger">{error}</p>}
        <form onSubmit={(event) => { event.preventDefault(); sendQuestion() }} className="flex gap-3 p-4">
          <TextField
            ref={inputRef}
            label=""
            aria-label={t('ask.placeholder')}
            placeholder={t('ask.placeholder')}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            className="[&>div:first-child]:hidden min-w-0 flex-1"
          />
          <button type="submit" className="h-11 w-20 shrink-0 rounded-xl bg-gradient-to-b from-brand-500 to-brand-700 text-sm font-medium text-white shadow-md shadow-brand-700/30">{t('ask.send')}</button>
        </form>
      </section>

      <aside className="space-y-5">
        <section className="rounded-2xl border border-line bg-white p-5">
          <h2 className="font-display text-lg font-semibold">{t('ask.trying')}</h2>
          <div className="mt-3 space-y-3">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => sendQuestion(t(suggestion))}
                className="h-11 w-full rounded-md border border-line bg-white px-3 text-left text-sm text-brand-700 hover:border-brand-500 hover:bg-brand-50"
              >
                {t(suggestion)}
              </button>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-line bg-white p-5">
          <h2 className="font-display text-lg font-semibold">{t('ask.answerIn')}</h2>
          <div className="mt-3 grid grid-cols-2 gap-3">
            {['English', 'اردو'].map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setLanguage(option)}
                className={`h-11 rounded-lg text-sm font-medium ${language === option ? 'border-2 border-brand-700 bg-[#e8eff9] text-brand-800' : 'border border-line bg-white text-ink'}`}
              >
                {option}
              </button>
            ))}
          </div>
          {language === 'اردو' && <p className="mt-3 text-xs text-muted">{t('ask.urduNotice')}</p>}
        </section>

        <section className="rounded-2xl bg-[#e8eef7] p-5">
          <h2 className="font-display text-base font-semibold text-brand-700">{t('ask.goodKnow')}</h2>
          <p className="mt-2 text-sm leading-relaxed text-ink">{t('ask.goodKnowText')}</p>
          <p className="mt-3 text-xs text-muted">{t('ask.sources')}</p>
        </section>
      </aside>
    </div>
  )
}
