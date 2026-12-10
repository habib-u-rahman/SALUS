// One password rule shared by Register and Reset password:
// at least 8 characters, including a number and a symbol.
// Returns an error message, or '' when the password is fine.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

export const PASSWORD_HINT = 'At least 8 characters, including a number and a symbol'

export function passwordError(password) {
  if (password.length < 8 || !/\d/.test(password) || !/[^A-Za-z0-9\s]/.test(password)) {
    return PASSWORD_HINT + '.'
  }
  return ''
}
