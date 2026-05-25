# GCN Authentication Testing Playbook

## Test Credentials
- Email: `leader1@gcn-council.org` / Password: `GCNDemo123!`
- Phone: `+6512345678` / Password: `GCNDemo123!`

## API Smoke Tests

### 1. Email/password login (sets httpOnly cookies)
```bash
API="$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)"
curl -c /tmp/cookies.txt -s -X POST "$API/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d '{"email":"leader1@gcn-council.org","password":"GCNDemo123!"}' | python3 -m json.tool
```
Expect: `user`, `csrf_token`, `access_token`, `refresh_token`, `token_type` in body and `gcn_token`+`refresh_token`+`gcn_csrf_token` set as cookies.

### 2. Get current session via cookie
```bash
curl -b /tmp/cookies.txt -s "$API/api/auth/me" | python3 -m json.tool
```
Expect: user object without `_id` or `password_hash`.

### 3. Refresh token
```bash
curl -b /tmp/cookies.txt -c /tmp/cookies.txt -s -X POST "$API/api/auth/refresh" | python3 -m json.tool
```

### 4. Phone login
```bash
curl -s -X POST "$API/api/auth/phone/login" \
  -H 'Content-Type: application/json' \
  -d '{"phone":"+6512345678","password":"GCNDemo123!"}' | python3 -m json.tool
```

### 5. Forgot password
```bash
curl -s -X POST "$API/api/auth/forgot-password" \
  -H 'Content-Type: application/json' \
  -d '{"email":"leader1@gcn-council.org"}' | python3 -m json.tool
```

### 6. Logout (blacklists token)
```bash
curl -b /tmp/cookies.txt -s -X POST "$API/api/auth/logout" | python3 -m json.tool
```

### 7. Country lookup
```bash
curl -s "$API/api/auth/country-codes" | python3 -m json.tool | head -20
```

## Endpoints to verify exist
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET  /api/auth/me
- GET  /api/auth/session
- POST /api/auth/refresh
- GET  /api/auth/csrf
- POST /api/auth/forgot-password
- POST /api/auth/reset-password   (JSON body: {token, new_password})
- POST /api/auth/change-password
- POST /api/auth/phone/login
- POST /api/auth/phone/register
- POST /api/auth/phone/link
- POST /api/auth/google           (body: {credential})
- POST /api/auth/google/callback  (body: {code})
- POST /api/auth/apple            (body: {identity_token, user})
- POST /api/auth/facebook/callback
- POST /api/auth/2fa/setup
- POST /api/auth/2fa/verify
- POST /api/auth/2fa/verify-login
- POST /api/auth/2fa/disable
- POST /api/auth/2fa/regenerate-backup-codes
- POST /api/auth/passkey/register/start
- POST /api/auth/passkey/register/finish
- POST /api/auth/passkey/login/start
- POST /api/auth/passkey/login/finish
- GET  /api/auth/country-codes
- GET  /api/auth/countries
