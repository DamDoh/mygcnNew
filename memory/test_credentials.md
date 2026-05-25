# GCN Test Credentials

## Demo User Account (verified working)
- Email: `leader1@gcn-council.org`
- Password: `GCNDemo123!`
- Phone: `+6512345678`
- Phone country code: `+65`
- Full name: Alexandra Chen
- Sector: B (Business & Commerce)

## Login Methods

### Email + password
```
POST /api/auth/login
{"email": "leader1@gcn-council.org", "password": "GCNDemo123!"}
```

### Phone + password
```
POST /api/auth/phone/login
{"phone": "+6512345678", "password": "GCNDemo123!"}
```

### Google OAuth (direct, ID-token flow)
```
POST /api/auth/google
{"credential": "<google_id_token>"}
```
(Requires `GOOGLE_CLIENT_ID` in backend env and the current preview URL added to GCP "Authorized JavaScript origins".)

### Apple OAuth (direct, identity-token flow)
```
POST /api/auth/apple
{"identity_token": "<apple_jwt>", "user": {...}}
```
(Requires `APPLE_CLIENT_ID`, `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_PRIVATE_KEY` in backend env — NOT yet configured.)

### Passkey / WebAuthn
- `POST /api/auth/passkey/login/start`
- `POST /api/auth/passkey/login/finish`

## Response Shape (all login endpoints)
```
{
  "user": { ... },
  "csrf_token": "<plain>",
  "access_token": "<jwt>",
  "refresh_token": "<jwt>",
  "token_type": "bearer"
}
```
Cookies set on response: `gcn_token` (httpOnly), `refresh_token` (httpOnly), `gcn_csrf_token` (readable).

## Auth Endpoints
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET  /api/auth/me
- GET  /api/auth/session
- POST /api/auth/refresh
- GET  /api/auth/csrf
- POST /api/auth/forgot-password
- POST /api/auth/reset-password    (body: {token, new_password})
- POST /api/auth/change-password
- POST /api/auth/phone/login
- POST /api/auth/phone/register
- POST /api/auth/phone/link
- POST /api/auth/google
- POST /api/auth/google/callback
- POST /api/auth/apple
- POST /api/auth/facebook/callback
- POST /api/auth/2fa/setup
- POST /api/auth/2fa/verify           → returns plain backup_codes (shown ONCE)
- POST /api/auth/2fa/verify-login
- POST /api/auth/2fa/disable
- POST /api/auth/2fa/regenerate-backup-codes → returns plain codes (shown ONCE)
- GET  /api/auth/2fa/backup-codes       → returns count of remaining (no plain codes)
- POST /api/auth/passkey/register/start
- POST /api/auth/passkey/register/finish
- POST /api/auth/passkey/login/start
- POST /api/auth/passkey/login/finish
- GET  /api/auth/passkey/credentials
- DELETE /api/auth/passkey/credentials/{credential_id}
- PUT  /api/auth/complete-profile
- GET  /api/auth/country-codes
- GET  /api/auth/countries

## Database
- DB: `gcn_database` (via `MONGO_URL` + `DB_NAME` in `/app/backend/.env`)
- Reseed: `cd /app/backend && set -a && source .env && set +a && python3 seed_data.py`
