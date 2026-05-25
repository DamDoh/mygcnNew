# Google OAuth 2.0 Setup Guide

This guide explains how to set up Google OAuth 2.0 for the GCN application, replacing the Emergent OAuth proxy with Google's native consent screen.

## Overview

The application now uses Google's native OAuth 2.0 consent screen directly instead of routing through Emergent's authentication proxy. This provides:
- Direct Google authentication without third-party intermediaries
- Native Google consent screen with Google branding
- Standard OAuth 2.0 authorization code flow
- Better user trust and recognition

## Setup Steps

### 1. Create Google Cloud OAuth 2.0 Credentials

1. Go to the Google Cloud Console
2. Select or create a project
3. Navigate to APIs & Services -> Credentials
4. Click Create Credentials -> OAuth client ID
5. Configure the consent screen (External for production)
6. Add authorized domains (e.g., gcn-leaders-1.preview.emergentagent.com, localhost)
7. Add scopes: openid, email, profile
8. Create OAuth 2.0 Client ID (Web application)
9. Add redirect URIs:
   - Development: http://localhost:3000/auth/google/callback
   - Production: https://mobile-compose-hub.preview.emergentagent.com/auth/google/callback

### 2. Configure Environment Variables

Add to .env file:
```
GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:3000/auth/google/callback
```

### 3. Backend Implementation

The backend (backend/routes/auth.py) includes:
- POST /auth/google/callback: Handles Google OAuth callback
- Exchanges authorization code for access token
- Fetches user info from Google
- Creates or updates user in database
- Sets JWT token in httpOnly cookie

### 4. Frontend Implementation

The frontend includes:
- Google Sign-In Button with handleGoogleLogin()
- GoogleOAuthCallback component for handling redirect
- Uses Google's native OAuth URL: accounts.google.com/o/oauth2/v2/auth

## OAuth Flow

1. User clicks Sign in with Google
2. Redirects to Google's OAuth consent screen
3. User authenticates and consents
4. Google redirects with code parameter
5. Frontend sends code to backend /auth/google/callback
6. Backend exchanges code for tokens
7. Backend fetches user info from Google
8. Backend creates/updates user
9. Backend sets JWT cookie and returns user data
10. Frontend redirects to feed or profile completion

## Security Considerations

- Use HTTPS in production
- JWT stored in httpOnly, Secure cookies
- CSRF protection with separate tokens
- Consider adding state parameter for CSRF protection
- Consider PKCE for enhanced security

## Testing

Local: http://localhost:3000/auth/google/callback
Production: https://mobile-compose-hub.preview.emergentagent.com/auth/google/callback

## Migration from Emergent OAuth

Existing users with oauth_provider: google can continue using Google OAuth.
No migration needed - users matched by email address.
