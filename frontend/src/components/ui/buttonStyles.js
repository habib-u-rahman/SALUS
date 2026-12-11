// Class names for the two button looks, so a <Link> can look like a button.
// Belongs to: Module 9 Login & Role-Based Access (frontend side).

const base =
  'flex h-10 w-full items-center justify-center rounded-xl text-sm font-medium transition duration-150 hover:-translate-y-0.5 active:translate-y-0 focus:outline-none focus-visible:ring-4 focus-visible:ring-brand-600/30 disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:translate-y-0 xl:h-11 xl:text-base'

export const buttonStyles = {
  primary: `${base} bg-gradient-to-b from-brand-500 to-brand-700 text-white shadow-md shadow-brand-700/30 hover:from-brand-600 hover:to-brand-800 hover:shadow-lg hover:shadow-brand-700/40`,
  outline: `${base} border-2 border-brand-700 bg-white text-brand-800 hover:bg-brand-50`,
}
