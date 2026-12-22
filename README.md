# FLORAai 🌿

FLORAai identifies plants and screens selected crop leaves using bundled ONNX models. No third-party plant API key is required. See [scanner setup and evaluation](SCANNER.md).

Built with **FastAPI + MongoDB + React** and a complete JWT authentication system.

---

## Features

- Public marketing homepage (browse without an account).
- Full email + password auth: register, login, logout, refresh, email verification, password reset.
- Protected dashboard: upload/capture plant photo → server-side plant identification or crop screening → saved report.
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
  `httpOnly`, `Secure`, `SameSite=Lax` cookies by default on Vercel. Frontend auto-refreshes
  on 401.
- **Sessions**: refresh tokens are backed by a `sessions` collection — logout, password reset and
  account deletion revoke sessions server-side (token invalidation).
- **Brute force**: 5 failed logins per email trigger a 15-minute lockout (`login_attempts`).
- **Account enumeration**: login and forgot-password return generic responses; forgot-password
  always says "if an account exists…".
- **RBAC**: admin routes require `role=admin`; frontend `AdminRoute` guards the UI, backend
  `require_admin` guards the API.
- **Data isolation**: every scan/history/export query is scoped to the authenticated user id.
- **Input validation**: Pydantic models validate all request bodies; CORS restricted to the
  configured frontend origin with credentials.

## Persistent accounts on Vercel

Use one shared MongoDB database. Configure MONGO_URL in the Vercel production environment. The backend also accepts MONGODB_URI, MONGODB_URL and MONGO_URI, in that order after MONGO_URL. Remove any stale localhost value. Keep DB_NAME set to the existing database name. If omitted, the URI database or test_database is used. Allow the application to reach the cluster and grant read/write and index creation on the app database. Store a private stable JWT_SECRET in Vercel or use the automatically generated database key. Never commit actual credentials. Redeploy after changing environment settings.

GET /api/status reports storage readiness. Unconfigured storage prevents account creation and scan writes. A successful save requires an acknowledged MongoDB write. Users who only existed in a terminated server process need to register again. Older sessions may require a new login. History returns thumbnails and loads the full photograph when a report opens.

Run `python tests/persistence_check.py` from backend with MongoDB running locally on port 27017. The check uses and removes a randomly named temporary database. It verifies restart persistence, duplicate registration, logout, refresh, image retrieval, isolation, and deletion.

## Plant analysis

Choose Identify a plant or select the known crop for leaf screening. Inconclusive matches have no numerical health rating. Previous reports retain their original source. Only configured administrator credentials are seeded. Supply a stable random JWT_SECRET for sessions shared across server instances.

## Environment variables

Backend (`/app/backend/.env`):

```
MONGO_URL=...            DB_NAME=...            CORS_ORIGINS=*
FRONTEND_URL=<frontend origin>
JWT_SECRET=<random 64-char hex>
ADMIN_EMAIL=...          ADMIN_PASSWORD=...
EMERGENT_EMAIL_KEY=...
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
