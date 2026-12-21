# FLORAai 🌿

FLORAai compares photos with 46 reference plants and supports optional Plant.id identification and health assessment beyond that catalogue. See [scanner setup and evaluation](SCANNER.md) before deploying.

Built with **FastAPI + MongoDB + React** and a complete JWT authentication system.

---

## Features

- Public marketing homepage (browse without an account).
- Full email + password auth: register, login, logout, refresh, email verification, password reset.
- Protected dashboard: upload/capture plant photo → local comparison or optional Plant.id suggestions → saved report.
- Private scan history with search, status filter, detail view, delete and JSON data export.
- Profile management, preferences & privacy settings, password change, account deletion.
- Role-based access control (user / admin) with a protected admin dashboard (stats, charts,
  user role management, scan logs).

## Pages / Routes

`/` `/login` `/signup` `/forgot-password` `/reset-password` `/verify-email` `/dashboard`
`/history` `/profile` `/settings` `/admin`

## API

```
POST   /api/auth/register          POST   /api/auth/login
POST   /api/auth/logout            POST   /api/auth/refresh
GET    /api/auth/me                POST   /api/auth/verify-email
POST   /api/auth/resend-verification
POST   /api/auth/forgot-password   POST   /api/auth/reset-password
PATCH  /api/users/me               PATCH  /api/users/me/password
DELETE /api/users/me               GET    /api/users/me/history   GET /api/users/me/export
GET    /api/spices
POST   /api/scans                  GET /api/scans   GET/DELETE /api/scans/{id}
GET    /api/admin/stats            GET /api/admin/users   GET /api/admin/scans
PATCH  /api/admin/users/{id}/role
```

## Security measures

- **Passwords**: bcrypt hashing; strong-password rule (8+ chars, upper, lower, digit, special),
  enforced on both frontend and backend.
- **Tokens**: short-lived JWT access token (15 min) + refresh token (7 days), both stored as
  `httpOnly`, `Secure`, `SameSite=None` cookies (never exposed to JS or URLs). Frontend auto-refreshes
  on 401.
- **Sessions**: refresh tokens are backed by a `sessions` collection — logout, password reset and
  account deletion revoke sessions server-side (token invalidation).
- **Brute force**: 5 failed logins per IP+email trigger a 15-minute lockout (`login_attempts`).
- **Account enumeration**: login and forgot-password return generic responses; forgot-password
  always says "if an account exists…".
- **RBAC**: admin routes require `role=admin`; frontend `AdminRoute` guards the UI, backend
  `require_admin` guards the API.
- **Data isolation**: every scan/history/export query is scoped to the authenticated user id.
- **Input validation**: Pydantic models validate all request bodies; CORS restricted to the
  configured frontend origin with credentials.

## Email verification (optional but documented)

Transactional email uses Emergent's managed **Resend** integration (no Resend key required — the
platform owns the provider account). On registration a 24h verification link is emailed; password
reset sends a 1h link. **For local development, both links are also printed to the backend logs**
with a `[DEV]` prefix, so you can verify/reset without a real inbox:

```
tail -f /var/log/supervisor/backend.*.log | grep "\[DEV\]"
```

Email verification is **optional** — unverified users can still use the app, but the dashboard shows
a reminder banner.

## Plant analysis

Local comparisons use image resemblance only. For wider species identification, set PLANT_ID_API_KEY on the backend and explicitly enable Plant.id for each new photo. Unknown results carry no numeric health rating. Earlier scans retain their original scores.

## Environment variables

Backend (`/app/backend/.env`):

```
MONGO_URL=...            DB_NAME=...            CORS_ORIGINS=*
FRONTEND_URL=<frontend origin>
JWT_SECRET=<random 64-char hex>
ADMIN_EMAIL=...          ADMIN_PASSWORD=...
PLANT_ID_API_KEY=...     EMERGENT_EMAIL_KEY=...
EMAIL_FROM_NAME=FLORAai  EMAIL_REPLY_TO=<owner inbox>
```

Frontend (`/app/frontend/.env`): `REACT_APP_BACKEND_URL=<backend origin>`

## Local development

Services are managed by supervisor (backend :8001, frontend :3000, MongoDB).

```
sudo supervisorctl restart backend
sudo supervisorctl restart frontend
```

A default **admin** account is seeded on startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD`
(see `/app/memory/test_credentials.md`).

## Deployment Guide

### Option 1: Docker Compose (Recommended for Any Cloud / VPS)
Run the entire production stack (Frontend, Backend, and MongoDB) with a single command:

```bash
# 1. Clone repository
git clone https://github.com/AMRUTACHARI/Amrutproject.git
cd Amrutproject

# 2. Configure environment files from templates
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 3. Edit backend/.env with your production keys & secrets
# 4. Start all services
docker compose up -d --build
```
Your frontend will be accessible on port `3000`, backend on port `8001`, and MongoDB on port `27017`.

### Option 2: Render / Railway / Fly.io / VPS
1. **Backend**:
   - Build command: `pip install -r requirements.txt`
   - Start command: `python -m uvicorn server:app --host 0.0.0.0 --port $PORT`
   - Environment variables: Set the variables defined in `backend/.env.example`.
2. **Frontend**:
   - Build command: `yarn build` (or `npm run build`)
   - Output directory: `build`
   - Environment variable: `REACT_APP_BACKEND_URL=https://your-backend-api.com`

---

## Assumptions

- Frontend and backend are served from the same origin via ingress, so auth cookies are first-party.
- MongoDB is the single datastore; TTL indexes auto-expire reset/verification tokens.
- Account deletion is a **soft delete** (status flipped, email tombstoned, sessions revoked).
