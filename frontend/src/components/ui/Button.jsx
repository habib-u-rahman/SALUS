// Action button used on the auth screens (primary or outline, with a loading state).
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

import { buttonStyles } from './buttonStyles.js'

export default function Button({ children, loading = false, variant = 'primary', className = '', ...props }) {
  return (
    <button
      className={`${buttonStyles[variant]} ${className}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading ? 'Please wait…' : children}
    </button>
  )
}
