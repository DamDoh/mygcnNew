# GCN Test Credentials

## Demo User Account
- Email: leader1@gcn-council.org
- Password: GCNDemo123!
- Phone: +6512345678

## Login Methods
- **Email Login**: POST /api/auth/login with {"email": "leader1@gcn-council.org", "password": "GCNDemo123!"}
- **Phone Login**: POST /api/auth/phone/login with {"phone": "+6512345678", "password": "GCNDemo123!"}
- Both return: {user, access_token, csrf_token, refresh_token, token_type}
- Both set httpOnly cookies (gcn_token, refresh_token)

## Social Login
- Google (Direct OAuth via @react-oauth/google): POST /api/auth/google with {"credential": "<google_id_token>"}
- Facebook OAuth: Available via button on login page
