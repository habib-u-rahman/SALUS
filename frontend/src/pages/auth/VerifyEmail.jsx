// Email verification: six one-digit boxes, resend with a 45-second cooldown.
// The email comes from the Register page via router state.
// Belongs to: Module 9 Login & Role-Based Access.

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import FormError from '../../components/auth/FormError.jsx'
import Button from '../../components/ui/Button.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { errorMessage, resendCode, verifyEmail } from '../../services/authApi.js'

const LENGTH = 6
const COOLDOWN = 45

function mmss(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}

export default function VerifyEmail() {
  const { state } = useLocation()
  const navigate = useNavigate()
  const { completeSession } = useAuth()
  const email = state?.email
  const role = state?.role

  const [digits, setDigits] = useState(Array(LENGTH).fill(''))
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [secondsLeft, setSecondsLeft] = useState(COOLDOWN)
  const inputs = useRef([])

  // Countdown for the resend link.
  useEffect(() => {
    if (secondsLeft <= 0) return
    const t = setTimeout(() => setSecondsLeft((s) => s - 1), 1000)
    return () => clearTimeout(t)
  }, [secondsLeft])

  useEffect(() => {
    inputs.current[0]?.focus()
  }, [])

  const code = digits.join('')

  function setDigit(index, value) {
    setDigits((d) => d.map((v, i) => (i === index ? value : v)))
  }

  function onChange(index, e) {
    const value = e.target.value.replace(/\D/g, '')
    if (!value) return setDigit(index, '')
    setDigit(index, value.slice(-1))
    setError('')
    if (index < LENGTH - 1) inputs.current[index + 1]?.focus()
  }

  function onKeyDown(index, e) {
    if (e.key === 'Backspace' && !digits[index] && index > 0) {
      inputs.current[index - 1]?.focus()
    } else if (e.key === 'ArrowLeft' && index > 0) {
      inputs.current[index - 1]?.focus()
    } else if (e.key === 'ArrowRight' && index < LENGTH - 1) {
      inputs.current[index + 1]?.focus()
    }
  }

  function onPaste(e) {
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, LENGTH)
    if (!pasted) return
    e.preventDefault()
    setDigits(Array.from({ length: LENGTH }, (_, i) => pasted[i] ?? ''))
    inputs.current[Math.min(pasted.length, LENGTH - 1)]?.focus()
  }

  async function onSubmit(e) {
    e.preventDefault()
    if (code.length < LENGTH) return setError(`Enter all ${LENGTH} digits.`)
    setError('')
    setLoading(true)
    try {
      const data = await verifyEmail({ email, code })
      // Patients are auto-signed-in on verification (tokens come back); staff
      // move to pending_approval instead and must sign in once approved.
      if (data.access_token) {
        navigate(completeSession(data), { replace: true, state: { email, role } })
      } else {
        navigate('/under-review', { state: { email, role } })
      }
    } catch (err) {
      setError(errorMessage(err))
      setDigits(Array(LENGTH).fill(''))
      inputs.current[0]?.focus()
    } finally {
      setLoading(false)
    }
  }

  async function onResend() {
    setError('')
    try {
      await resendCode({ email })
      setSecondsLeft(COOLDOWN)
      setDigits(Array(LENGTH).fill(''))
      inputs.current[0]?.focus()
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  // Opened directly (e.g. page refresh) with no email to verify.
  if (!email) {
    return (
      <div className="space-y-4">
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Verify your email</h1>
        <p className="text-sm text-muted xl:text-base">
          We could not find an email to verify. Please create your account first.
        </p>
        <Link to="/register" className="inline-block font-medium text-brand-700 hover:underline">
          Go to Create account
        </Link>
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4 xl:space-y-5">
      <div>
        <h1 className="font-display text-2xl font-semibold tracking-tight xl:text-[32px]">Verify your email</h1>
        <p className="mt-1.5 text-sm text-muted xl:text-base">
          We sent a 6-digit code to <span className="break-all">{email}</span>. Enter it below to continue.
        </p>
      </div>

      <div className="flex justify-between gap-2 sm:gap-3" onPaste={onPaste}>
        {digits.map((digit, i) => (
          <input
            key={i}
            ref={(el) => {
              inputs.current[i] = el
            }}
            value={digit}
            onChange={(e) => onChange(i, e)}
            onKeyDown={(e) => onKeyDown(i, e)}
            onFocus={(e) => e.target.select()}
            inputMode="numeric"
            autoComplete={i === 0 ? 'one-time-code' : 'off'}
            maxLength={1}
            aria-label={`Digit ${i + 1} of ${LENGTH}`}
            className={`h-14 w-full min-w-0 rounded-xl border text-center text-2xl font-medium text-brand-800 outline-none transition focus:border-brand-600 focus:ring-4 focus:ring-brand-600/15 xl:h-[76px] xl:text-3xl ${
              error ? 'border-danger bg-danger/5' : digit ? 'border-brand-600 bg-brand-50' : 'border-line bg-white'
            }`}
          />
        ))}
      </div>

      <FormError>{error}</FormError>
      <Button type="submit" loading={loading}>
        Verify
      </Button>

      <p className="text-center text-sm text-muted xl:text-base">
        Didn&apos;t get the code?{' '}
        {secondsLeft > 0 ? (
          <span className="font-medium text-brand-700">Resend in {mmss(secondsLeft)}</span>
        ) : (
          <button type="button" onClick={onResend} className="font-medium text-brand-700 hover:underline">
            Resend code
          </button>
        )}
      </p>
    </form>
  )
}
