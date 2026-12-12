# SALUS Frontend

React 19 + Vite + Tailwind CSS 4 web app for the four SALUS roles.

```bash
cp .env.example .env      # VITE_API_URL=http://localhost:8000
npm install
npm run dev               # http://localhost:5173
npm run build             # production build in dist/
npm run lint
```

## Structure

| Folder | Contents |
|---|---|
| `src/pages/auth` | Sign in, register, email verification, password reset, account under review |
| `src/pages/doctor` | Ward overview, alerts, alert detail, admission form |
| `src/pages/nurse` | My patients (bedside cards and alerts) |
| `src/pages/shared` | Patient record used by doctors and nurses |
| `src/pages/patient` | Patient home (English and Urdu) |
| `src/pages/admin` | Overview, account requests, users, monitor feed, alert settings, audit log |
| `src/components/clinical` | Risk displays, charts (Recharts), reasoning trace, alert actions, bedside entry form, timeline |
| `src/context` | `AuthContext` (session), `LiveContext` (one WebSocket for live events) |
| `src/services` | `api.js` (Axios + token refresh), `authApi.js`, `clinicalApi.js`, `socket.js` |
| `src/routes` | Role-based route tables and guards |

Every role only reaches its own pages in the browser, and the backend
checks the role again on every request.
