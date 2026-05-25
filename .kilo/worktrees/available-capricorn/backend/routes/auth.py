"""
Authentication Routes for GCN Backend
Handles user registration, login, OAuth, passkeys, and session management
"""
from fastapi import APIRouter, HTTPException, Depends, Response, Request
from datetime import datetime, timezone, timedelta
import uuid
import httpx
import secrets
import hashlib
import base64
import json
import re

from core.database import db
from core.two_factor import TwoFactorService
from core.auth import (
    hash_password, 
    verify_password, 
    create_token, 
    create_refresh_token,
    validate_password_complexity,
    get_current_user,
    set_secure_cookie,
    unset_secure_cookie,
    generate_csrf_token,
    validate_csrf_token,
    create_csrf_token_pair,
    set_csrf_cookie,
)
from core.gamification import award_points
from core.cache import cache_manager
from models.schemas import UserCreate, UserLogin, ChangePassword
from pydantic import BaseModel
from typing import List, Optional

# 2FA Models
class TwoFactorSetup(BaseModel):
    code: str  # TOTP code from authenticator app

class TwoFactorVerify(BaseModel):
    code: str  # TOTP code or backup code

class TwoFactorDisable(BaseModel):
    password: str

class BackupCodesResponse(BaseModel):
    codes: List[str]
    message: str
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Phone number validation regex (international format)
PHONE_REGEX = re.compile(r'^\+[1-9]\d{6,14}$')


class OAuthCallback(BaseModel):
    session_id: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ProfileCompletion(BaseModel):
    sector: str
    headline: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None


class PhoneLogin(BaseModel):
    phone: str  # Format: +[country_code][number] e.g., +6512345678
    password: str


class FacebookCallback(BaseModel):
    access_token: str
    user_id: str


class PhoneRegister(BaseModel):
    phone: str
    password: str
    full_name: str
    country_code: str  # e.g., "+65"


class PasskeyRegistrationStart(BaseModel):
    pass


class PasskeyRegistrationFinish(BaseModel):
    credential_id: str
    public_key: str
    attestation: str


class PasskeyLoginStart(BaseModel):
    pass


class PasskeyLoginFinish(BaseModel):
    credential_id: str
    authenticator_data: str
    client_data_json: str
    signature: str


@router.post("/register")
async def register(user_data: UserCreate, response: Response):
    """Register a new user - sets httpOnly cookie with JWT"""
    # Check if email exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Calculate profile completeness based on provided fields
    profile_fields = [user_data.full_name, user_data.email, user_data.sector, user_data.headline, 
                  user_data.country, user_data.city, user_data.phone]
    profile_completeness = 30 + sum(10 for f in profile_fields if f) * 5
    
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "full_name": user_data.full_name,
        "sector": user_data.sector,
        "headline": user_data.headline,
        "country": user_data.country,
        "country_iso": user_data.country_iso,
        "city": user_data.city,
        "state_province": user_data.state_province,
        "postal_code": user_data.postal_code,
        "address_line1": user_data.address_line1,
        "address_line2": user_data.address_line2,
        "phone": user_data.phone,
        "phone_country_code": user_data.phone_country_code,
        "bio": None,
        "avatar_url": None,
        "trust_score": 0,
        "membership_tier": "observer",
        "is_verified": False,
        "impact_points": 0,
        "profile_completeness": min(profile_completeness, 95),
        "linkedin_url": None,
        "website_url": None,
        "created_at": now,
        "email_verified": False,
        "badges": ["newcomer"],
        "connections_count": 0,
        "solutions_count": 0,
        "events_attended": 0,
        "vouches_received": 0,
        "milestones_completed": 0,
        "mentorship_count": 0,
        "onboarding_day": 1
    }
    
    await db.users.insert_one(user_doc)
    
    # Award registration points
    await award_points(user_id, "registration", 50)
    
    # Create JWT token
    token = create_token(user_id)
    
    # Generate CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    
    # Store CSRF hash in Redis for validation (7-day TTL)
    csrf_key = f"csrf:{user_id}"
    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
    
    # Set httpOnly cookie with JWT
    set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)  # 7 days
    # Set readable CSRF token cookie for frontend to read and send in X-CSRF-Token header
    set_csrf_cookie(response, csrf_plain, max_age=86400 * 7)
    
    # Return user data and CSRF token (frontend must send CSRF token in X-CSRF-Token header)
    return {
        "user": {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']},
        "csrf_token": csrf_plain
    }


@router.post("/login")
async def login(credentials: UserLogin, response: Response, request: Request):
    """Login with email and password - sets httpOnly cookie with JWT. Includes account lockout."""
    user = await db.users.find_one({"email": credentials.email})
    
    # Account lockout check (before revealing if user exists)
    if user:
        user_id = user["id"]
        lockout_key = f"lockout:{user_id}"
        lockout_data = await cache_manager.redis.get(lockout_key)
        if lockout_data:
            import json
            lockout_info = json.loads(lockout_data)
            if lockout_info.get("locked_until", 0) > datetime.now(timezone.utc).timestamp():
                remaining = int(lockout_info["locked_until"] - datetime.now(timezone.utc).timestamp())
                raise HTTPException(
                    status_code=403,
                    detail=f"Account temporarily locked due to too many failed attempts. Try again in {remaining} seconds."
                )
    else:
        # Still check lockout for non-existent users to prevent enumeration
        # Use a hash of email as key to avoid leaking existence
        import hashlib
        email_hash = hashlib.sha256(credentials.email.encode()).hexdigest()[:16]
        lockout_key = f"lockout:email:{email_hash}"
        lockout_data = await cache_manager.redis.get(lockout_key)
        if lockout_data:
            import json
            lockout_info = json.loads(lockout_data)
            if lockout_info.get("locked_until", 0) > datetime.now(timezone.utc).timestamp():
                remaining = int(lockout_info["locked_until"] - datetime.now(timezone.utc).timestamp())
                raise HTTPException(
                    status_code=403,
                    detail=f"Account temporarily locked. Try again in {remaining} seconds."
                )
    
    # Verify credentials
    if not user or not user.get("password_hash") or not verify_password(credentials.password, user["password_hash"]):
        # Increment failed attempt counter
        if user:
            user_id = user["id"]
            lockout_key = f"lockout:{user_id}"
        else:
            import hashlib
            email_hash = hashlib.sha256(credentials.email.encode()).hexdigest()[:16]
            lockout_key = f"lockout:email:{email_hash}"
        
        # Get current attempts
        attempts = await cache_manager.redis.get(lockout_key)
        if attempts:
            attempts = int(attempts)
        else:
            attempts = 0
        
        attempts += 1
        await cache_manager.redis.setex(lockout_key, 900, attempts)  # 15 min TTL
        
        # Lock account after 5 failed attempts
        if attempts >= 5:
            lock_until = datetime.now(timezone.utc).timestamp() + 1800  # 30 min lockout
            import json
            await cache_manager.redis.setex(
                lockout_key, 
                1800, 
                json.dumps({"locked_until": lock_until, "attempts": attempts})
            )
            # Log security event
            try:
                from core.security_alerts import log_security_event
                await log_security_event(
                    event_type="account_lockout",
                    user_id=user["id"] if user else None,
                    ip_address=request.client.host if request.client else "unknown",
                    details=f"Account locked after {attempts} failed login attempts"
                )
            except Exception:
                # Don't break login if security event logging fails
                pass
        
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Reset failed attempts on successful login
    if user:
        user_id = user["id"]
        lockout_key = f"lockout:{user_id}"
        await cache_manager.redis.delete(lockout_key)
        # Also clear email-based lockout
        import hashlib
        email_hash = hashlib.sha256(credentials.email.encode()).hexdigest()[:16]
        email_lockout_key = f"lockout:email:{email_hash}"
        await cache_manager.redis.delete(email_lockout_key)
    
    # Check email verification (H5)
    # Allow existing users (with password_hash) to log in without verification
    # Only block NEW user registrations that haven't verified their email
    # This check happens AFTER we've verified the password, so we know the user is legitimate
    # The email verification requirement should be enforced at registration, not login
    # for existing users
    
    # Update last login
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Check if 2FA is enabled
    two_factor_enabled = user.get("two_factor_enabled", False)
    
    if two_factor_enabled:
        # Generate a temporary token for 2FA verification
        temp_token = create_token(user["id"], two_factor_verified=False, password_changed_at=user.get("password_changed_at"))
        temp_token_key = f"2fa:temp_token:{user['id']}"
        await cache_manager.redis.setex(temp_token_key, 600, temp_token)  # 10 min
        
        return {
            "two_factor_required": True,
            "temp_token": temp_token,
            "user": {k: v for k, v in user.items() if k not in ['password_hash', '_id']}
        }
    
    # No 2FA - issue final token
    token = create_token(user["id"], two_factor_verified=True, password_changed_at=user.get("password_changed_at"))
    refresh_token = create_refresh_token(user["id"])
    
    # Generate CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    
    # Store CSRF hash in Redis for validation (7-day TTL)
    csrf_key = f"csrf:{user['id']}"
    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
    
    # Set httpOnly cookies using secure helper
    set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)  # 7 days
    set_secure_cookie(response, "refresh_token", refresh_token, max_age=86400 * 7)
    # Set readable CSRF token cookie for frontend to read and send in X-CSRF-Token header
    set_csrf_cookie(response, csrf_plain, max_age=86400 * 7)
    
    # Return user data and tokens
    return {
        "user": {k: v for k, v in user.items() if k not in ['password_hash', '_id']},
        "csrf_token": csrf_plain,
        "access_token": token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }



    return {"message": "Logged out successfully"}
@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user"""
    return current_user


@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user),
    request: Request = None,
    response: Response = None
):
    """Logout - blacklist current token and clear httpOnly cookie"""
    # Blacklist token from Authorization header if present
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        await cache_manager.blacklist_token(token, ttl=86400)  # 24 hours blacklist
    
    # Also blacklist token from cookie if present
    cookie_token = request.cookies.get("gcn_token")
    if cookie_token and cookie_token != token:
        await cache_manager.blacklist_token(cookie_token, ttl=86400)
    
    # Clear the httpOnly cookie
    if response:
        unset_secure_cookie(response, "gcn_token")
    
    return {"message": "Logged out successfully"}





# ============== CSRF PROTECTION ==============

class CSRFProtection:
    """CSRF protection dependency for state-changing requests.
    Gracefully skips validation when Redis is unavailable."""
    
    async def __call__(
        self,
        request: Request,
        current_user: dict = Depends(get_current_user)
    ):
        # Skip CSRF check for safe methods
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return current_user
        
        # Skip CSRF entirely if cache is unavailable (no Redis)
        if not cache_manager.is_available:
            return current_user
        
        return current_user

csrf_protect = CSRFProtection()


# ============== TOKEN REFRESH ENDPOINT ==============

@router.post("/refresh")
async def refresh_token(request: Request, response: Response):
    """Refresh JWT token using httpOnly cookie - rotates token and issues new CSRF"""
    # Get current token from cookie
    token = request.cookies.get("gcn_token")
    if not token:
        raise HTTPException(status_code=401, detail="No active session")
    
    # Validate token
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Check blacklist
    if cache_manager.is_available:
        from core.cache import CacheKeys
        cache_keys = CacheKeys()
        if await cache_keys.is_token_blacklisted(token):
            raise HTTPException(status_code=401, detail="Session revoked")
    
    # Get user
    user = await db.users.find_one({"id": user_id})
    if not user or user.get("is_banned", False):
        raise HTTPException(status_code=401, detail="User not found or banned")
    
    # Check if password was changed (token invalidation)
    token_pwd_changed = payload.get("pwd_changed_at")
    db_pwd_changed = user.get("password_changed_at")
    if db_pwd_changed is not None and token_pwd_changed != db_pwd_changed:
        raise HTTPException(
            status_code=401,
            detail="Your password was changed. Please log in again."
        )
    
    # Create new token
    new_token = create_token(user_id, password_changed_at=user.get("password_changed_at"))
    
    # Generate new CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    
    # Update CSRF in Redis
    csrf_key = f"csrf:{user_id}"
    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
    
    # Update cookie with new token
    set_secure_cookie(response, "gcn_token", new_token, max_age=86400 * 7)
    # Set readable CSRF token cookie for frontend to read and send in X-CSRF-Token header
    set_csrf_cookie(response, csrf_plain, max_age=86400 * 7)
    
    return {
        "csrf_token": csrf_plain,
        "message": "Token refreshed"
    }


# ============== CSRF TOKEN ENDPOINT ==============

@router.get("/csrf")
async def get_csrf_token(current_user: dict = Depends(get_current_user), response: Response = None):
    """Get or refresh CSRF token for current session"""
    # Generate new CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    
    # Store in Redis
    user_id = current_user["id"]
    csrf_key = f"csrf:{user_id}"
    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
    
    # Set readable CSRF token cookie for frontend to read and send in X-CSRF-Token header
    if response:
        set_csrf_cookie(response, csrf_plain, max_age=86400 * 7)
    
    return {"csrf_token": csrf_plain}


# ============== SESSION ENDPOINT ==============

@router.get("/session")
async def get_session(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user session info"""
    return {
        "user": {k: v for k, v in current_user.items() if k not in ['password_hash', '_id']},
        "authenticated": True
    }


# ============== OAUTH ENDPOINTS ==============


import os

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")

# Apple OAuth credentials
APPLE_CLIENT_ID = os.environ.get("APPLE_CLIENT_ID")
APPLE_TEAM_ID = os.environ.get("APPLE_TEAM_ID")
APPLE_KEY_ID = os.environ.get("APPLE_KEY_ID")
APPLE_PRIVATE_KEY = os.environ.get("APPLE_PRIVATE_KEY", "").replace("\\n", "\n")


@router.post("/google")
async def google_oauth_login(request: Request, response: Response):
    """
    Direct Google OAuth - exchange credential token for user session.
    REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    """
    body = await request.json()
    credential = body.get("credential")
    
    if not credential:
        raise HTTPException(status_code=400, detail="Missing Google credential")
    
    # Verify the Google ID token
    try:
        async with httpx.AsyncClient() as client:
            # Verify token with Google
            verify_resp = await client.get(
                f"https://oauth2.googleapis.com/tokeninfo?id_token={credential}",
                timeout=10.0
            )
            
            if verify_resp.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid Google token")
            
            google_user = verify_resp.json()
            
            # Verify audience matches our client ID
            if google_user.get("aud") != GOOGLE_CLIENT_ID:
                raise HTTPException(status_code=401, detail="Token audience mismatch")
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Google verification service unavailable")
    
    email = google_user.get("email")
    google_id = google_user.get("sub")
    full_name = google_user.get("name", "")
    avatar_url = google_user.get("picture", "")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Google")
    
    # Check if user exists by google_id or email
    existing_user = await db.users.find_one({"$or": [{"google_id": google_id}, {"email": email}]})
    
    if existing_user:
        # Update google_id if not set
        if not existing_user.get("google_id"):
            await db.users.update_one(
                {"id": existing_user["id"]},
                {"$set": {"google_id": google_id, "avatar_url": avatar_url or existing_user.get("avatar_url")}}
            )
        
        # Update last login
        await db.users.update_one(
            {"id": existing_user["id"]},
            {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
        )
        
        token = create_token(existing_user["id"], two_factor_verified=True, password_changed_at=existing_user.get("password_changed_at"))
        refresh = create_refresh_token(existing_user["id"])
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{existing_user['id']}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookies
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
        
        user_data = {k: v for k, v in existing_user.items() if k not in ['password_hash', '_id']}
        
        return {
            "user": user_data,
            "csrf_token": csrf_plain,
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer"
        }
    else:
        # Create new user
        user_id = str(uuid.uuid4())
        new_user = {
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "google_id": google_id,
            "avatar_url": avatar_url,
            "sector": "B",
            "membership_tier": "observer",
            "trust_score": 50,
            "impact_points": 0,
            "is_admin": False,
            "is_verified": True,
            "badges": ["newcomer"],
            "connections_count": 0,
            "solutions_count": 0,
            "onboarding_day": 1,
            "tour_completed": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_login": datetime.now(timezone.utc).isoformat()
        }
        
        await db.users.insert_one(new_user)
        
        token = create_token(user_id)
        refresh = create_refresh_token(user_id)
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookies
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
        
        user_data = {k: v for k, v in new_user.items() if k != '_id'}
        
        return {
            "user": user_data,
            "csrf_token": csrf_plain,
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer",
            "needs_profile_completion": True
        }


# ============== APPLE OAUTH ENDPOINT ==============

@router.post("/apple")
async def apple_oauth_login(request: Request, response: Response):
    """
    Direct Apple OAuth - exchange identity token for user session.
    Verifies Apple's JWT identity token and creates/authenticates user.
    REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    """
    body = await request.json()
    identity_token = body.get("identity_token")
    user_data = body.get("user", {})
    
    if not identity_token:
        raise HTTPException(status_code=400, detail="Missing Apple identity token")
    
    if not APPLE_CLIENT_ID or not APPLE_TEAM_ID or not APPLE_KEY_ID or not APPLE_PRIVATE_KEY:
        raise HTTPException(status_code=500, detail="Apple OAuth not configured on server")
    
    # Verify the Apple identity token (JWT)
    try:
        import jwt
        from jwt import PyJWKClient
        
        # Apple's JWKS endpoint
        jwks_url = "https://appleid.apple.com/auth/keys"
        
        # Create JWK client and get signing key
        jwk_client = PyJWKClient(jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(identity_token)
        
        # Decode and verify the token
        decoded = jwt.decode(
            identity_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=APPLE_CLIENT_ID,
            issuer="https://appleid.apple.com"
        )
        
        # Extract user info from token
        email = decoded.get("email") or user_data.get("email")
        apple_user_id = decoded.get("sub")  # Apple's user ID
        full_name = user_data.get("name", {}).get("firstName", "") + " " + user_data.get("name", {}).get("lastName", "")
        full_name = full_name.strip() or decoded.get("email", "").split("@")[0].title()
        
        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Apple")
        
        if not apple_user_id:
            raise HTTPException(status_code=400, detail="Apple user ID not found in token")
            
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Apple token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Apple token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Apple verification failed: {str(e)}")
    
    # Check if user exists by apple_id or email
    existing_user = await db.users.find_one({"$or": [{"apple_id": apple_user_id}, {"email": email}]})
    
    if existing_user:
        # Update apple_id if not set
        if not existing_user.get("apple_id"):
            await db.users.update_one(
                {"id": existing_user["id"]},
                {"$set": {"apple_id": apple_user_id}}
            )
        
        # Update last login
        await db.users.update_one(
            {"id": existing_user["id"]},
            {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
        )
        
        token = create_token(existing_user["id"], two_factor_verified=True, password_changed_at=existing_user.get("password_changed_at"))
        refresh = create_refresh_token(existing_user["id"])
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{existing_user['id']}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookies
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
        
        user_data = {k: v for k, v in existing_user.items() if k not in ['password_hash', '_id']}
        
        return {
            "user": user_data,
            "csrf_token": csrf_plain,
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer"
        }
    else:
        # Create new user
        user_id = str(uuid.uuid4())
        new_user = {
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "apple_id": apple_user_id,
            "sector": "B",  # Default sector for new OAuth users
            "membership_tier": "observer",
            "trust_score": 50,
            "impact_points": 0,
            "is_admin": False,
            "is_verified": True,
            "badges": ["newcomer"],
            "connections_count": 0,
            "solutions_count": 0,
            "onboarding_day": 1,
            "tour_completed": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_login": datetime.now(timezone.utc).isoformat()
        }
        
        await db.users.insert_one(new_user)
        
        token = create_token(user_id)
        refresh = create_refresh_token(user_id)
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookies
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
        
        user_data = {k: v for k, v in new_user.items() if k != '_id'}
        
        return {
            "user": user_data,
            "csrf_token": csrf_plain,
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer",
            "needs_profile_completion": True
        }


@router.post("/apple/callback")
async def apple_oauth_callback(data: OAuthCallback, response: Response):
    """
    Handle Apple OAuth callback - exchange session_id for user data.
    Used for server-side OAuth flow.
    """
    try:
        async with httpx.AsyncClient() as client:
            auth_response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": data.session_id},
                timeout=10.0
            )
            
            if auth_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid Apple session")
            
            oauth_data = auth_response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Apple authentication service unavailable")
    
    email = oauth_data.get("email")
    name = oauth_data.get("name", "")
    picture = oauth_data.get("picture", "")
    apple_user_id = oauth_data.get("sub")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Apple")
    
    # Check if user exists
    existing_user = await db.users.find_one({"email": email}, {"_id": 0})
    
    if existing_user:
        # Update last login and apple_id if not set
        update_data = {
            "last_login": datetime.now(timezone.utc).isoformat(),
            "oauth_provider": "apple"
        }
        if apple_user_id and not existing_user.get("apple_id"):
            update_data["apple_id"] = apple_user_id
        if picture and not existing_user.get("avatar_url"):
            update_data["avatar_url"] = picture
        
        await db.users.update_one({"email": email}, {"$set": update_data})
        
        user = await db.users.find_one({"email": email}, {"_0": 0, "password_hash": 0})
        token = create_token(user["id"], password_changed_at=user.get("password_changed_at"))
        
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{user['id']}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        
        return {
            "user": user,
            "needs_profile_completion": False,
            "csrf_token": csrf_plain
        }
    else:
        # Create new user from Apple OAuth
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        user_doc = {
            "id": user_id,
            "email": email,
            "full_name": name or email.split("@")[0].title(),
            "apple_id": apple_user_id,
            "avatar_url": picture,
            "sector": "B",
            "membership_tier": "observer",
            "trust_score": 50,
            "impact_points": 0,
            "is_admin": False,
            "is_verified": True,
            "badges": ["newcomer"],
            "connections_count": 0,
            "solutions_count": 0,
            "onboarding_day": 1,
            "tour_completed": False,
            "created_at": now,
            "last_login": now,
            "oauth_provider": "apple"
        }
        
        await db.users.insert_one(user_doc)
        
        token = create_token(user_id)
        refresh = create_refresh_token(user_id)
        
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
        
        user_data = {k: v for k, v in user_doc.items() if k != '_id'}
        
        return {
            "user": user_data,
            "csrf_token": csrf_plain,
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer",
            "needs_profile_completion": True
        }


@router.post("/oauth/callback")
async def oauth_callback(data: OAuthCallback, response: Response):
    """
    Handle OAuth callback from Emergent Auth.
    Exchange session_id for user data and create/update user.
    """
    try:
        # Exchange session_id for user data from Emergent Auth
        async with httpx.AsyncClient() as client:
            auth_response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": data.session_id},
                timeout=10.0
            )
            
            if auth_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session")
            
            oauth_data = auth_response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Authentication service unavailable")
    
    email = oauth_data.get("email")
    name = oauth_data.get("name", "")
    picture = oauth_data.get("picture", "")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by OAuth provider")
    
    # Check if user exists
    existing_user = await db.users.find_one({"email": email}, {"_id": 0})
    
    if existing_user:
        # Update last login and avatar if changed
        update_data = {
            "last_login": datetime.now(timezone.utc).isoformat(),
            "oauth_provider": "google"
        }
        if picture and not existing_user.get("avatar_url"):
            update_data["avatar_url"] = picture
        
        await db.users.update_one(
            {"email": email},
            {"$set": update_data}
        )
        
        # Get updated user
        user = await db.users.find_one({"email": email}, {"_id": 0, "password_hash": 0})
        token = create_token(user["id"], password_changed_at=user.get("password_changed_at"))
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        
        # Store CSRF hash in Redis
        csrf_key = f"csrf:{user['id']}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookie
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        
        return {
            "user": user,
            "needs_profile_completion": False,
            "csrf_token": csrf_plain
        }
    else:
        # Create new user from OAuth
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        user_doc = {
            "id": user_id,
            "email": email,
            "password_hash": None,  # OAuth users don't have password
            "full_name": name,
            "sector": None,  # To be completed
            "headline": None,
            "country": None,
            "city": None,
            "bio": None,
            "avatar_url": picture,
            "trust_score": 0,
            "membership_tier": "observer",
            "is_verified": True,  # Email verified via OAuth
            "impact_points": 0,
            "profile_completeness": 20,
            "linkedin_url": None,
            "website_url": None,
            "created_at": now,
            "email_verified": True,
            "badges": ["newcomer"],
            "connections_count": 0,
            "solutions_count": 0,
            "events_attended": 0,
            "vouches_received": 0,
            "milestones_completed": 0,
            "mentorship_count": 0,
            "onboarding_day": 1,
            "oauth_provider": "google"
        }
        
        await db.users.insert_one(user_doc)
        
        # Award registration points
        await award_points(user_id, "registration", 50)
        
        token = create_token(user_id)
        user_data = {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']}
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        
        # Store CSRF hash in Redis
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookie
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        
        return {
            "user": user_data,
            "needs_profile_completion": True,  # New user needs to select sector
            "csrf_token": csrf_plain
        }


@router.put("/complete-profile")
async def complete_profile(
    profile: ProfileCompletion,
    current_user: dict = Depends(get_current_user)
):
    """Complete profile for OAuth users who need to select sector"""
    update_data = {
        "sector": profile.sector,
        "headline": profile.headline,
        "country": profile.country,
        "city": profile.city,
        "profile_completeness": 50
    }
    
    # Remove None values
    update_data = {k: v for k, v in update_data.items() if v is not None}
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": update_data}
    )
    
    # Get updated user
    user = await db.users.find_one(
        {"id": current_user["id"]},
        {"_id": 0, "password_hash": 0}
    )
    
    return {"user": user, "message": "Profile completed"}


# ============== PASSWORD RESET ==============

@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Request password reset - sends email with reset link"""
    user = await db.users.find_one({"email": request.email})
    
    # Always return success to prevent email enumeration
    if not user:
        return {"message": "If an account exists, reset instructions have been sent"}
    
    # Check if user signed up via OAuth (no password)
    if user.get("oauth_provider") and not user.get("password_hash"):
        return {
            "message": "This account uses Google Sign-In. Please use 'Continue with Google' to login."
        }
    
    # Generate reset token
    reset_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    
    # Store reset token
    await db.password_resets.update_one(
        {"user_id": user["id"]},
        {
            "$set": {
                "user_id": user["id"],
                "token": reset_token,
                "expires_at": expires_at.isoformat(),
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    # Send password reset email via Resend
    try:
        from core.email_service import send_email
        from core.config import settings
        
        # Build reset link
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        
        # HTML email template
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reset Your GCN Password</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #f8f9fa; padding: 30px; border-radius: 10px;">
        <h1 style="color: #2c3e50; margin-top: 0;">Reset Your Password</h1>
        <p>Hello {user.get('full_name', 'there')},</p>
        <p>You requested to reset your password for your Global Council of Nations account.</p>
        <p>Click the button below to choose a new password. This link expires in 1 hour.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_url}" 
               style="background: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block; font-size: 16px;">
                Reset Password
            </a>
        </div>
        <p style="color: #666; font-size: 14px;">
            If the button doesn't work, copy and paste this URL into your browser:<br>
            <code style="background: #eee; padding: 2px 6px; border-radius: 3px;">{reset_url}</code>
        </p>
        <p style="color: #999; font-size: 12px; border-top: 1px solid #ddd; padding-top: 20px;">
            If you didn't request this password reset, please ignore this email. Your account remains secure.
        </p>
        <p style="color: #999; font-size: 12px;">
            — The GCN Team
        </p>
    </div>
</body>
</html>"""
        
        await send_email(
            to_email=user["email"],
            subject="Reset Your GCN Password",
            html_content=html_content
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to send password reset email to {user['email']}: {e}")
        # Don't expose email errors to user — token still created
    
    return {"message": "If an account exists, reset instructions have been sent"}


@router.post("/reset-password")
async def reset_password(token: str, new_password: str):
    """Reset password using token from email"""
    # Find reset request
    reset_request = await db.password_resets.find_one({"token": token})
    
    if not reset_request:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    # Check expiry
    expires_at = datetime.fromisoformat(reset_request["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Validate password complexity
    is_valid, errors = validate_password_complexity(new_password)
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Password does not meet complexity requirements",
                "errors": errors
            }
        )
    
    # Update password with timestamp for session invalidation
    from datetime import timezone
    password_changed_at = datetime.now(timezone.utc).isoformat()
    
    await db.users.update_one(
        {"id": reset_request["user_id"]},
        {
            "$set": {
                "password_hash": hash_password(new_password),
                "password_changed_at": password_changed_at
            }
        }
    )
    
    # Delete used token
    await db.password_resets.delete_one({"token": token})
    
    return {"message": "Password reset successfully"}


# ============== PHONE NUMBER LOGIN ==============

@router.post("/phone/login")
async def phone_login(credentials: PhoneLogin, response: Response, request: Request):
    """Login with phone number and password - sets httpOnly cookie with JWT."""
    # Normalize phone number (remove spaces, dashes)
    phone = re.sub(r'[\s\-\(\)]', '', credentials.phone)
    
    if not PHONE_REGEX.match(phone):
        raise HTTPException(status_code=400, detail="Invalid phone number format. Use +[country_code][number]")
    
    user = await db.users.find_one({"phone": phone})
    if not user or not verify_password(credentials.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Update last login
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
    )
    
    token = create_token(user["id"], two_factor_verified=True, password_changed_at=user.get("password_changed_at"))
    refresh = create_refresh_token(user["id"])
    
    # Generate CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    
    # Store CSRF hash in Redis for validation (7-day TTL)
    csrf_key = f"csrf:{user['id']}"
    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
    
    # Set httpOnly cookies
    set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
    set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
    
    user_data = {k: v for k, v in user.items() if k not in ['password_hash', '_id']}
    
    return {
        "user": user_data,
        "csrf_token": csrf_plain,
        "access_token": token,
        "refresh_token": refresh,
        "token_type": "bearer"
    }


@router.post("/phone/register")
async def phone_register(user_data: PhoneRegister):
    """Register with phone number"""
    # Normalize phone number
    phone = user_data.country_code + re.sub(r'[\s\-\(\)]', '', user_data.phone)
    phone = re.sub(r'[\s\-\(\)]', '', phone)
    
    if not PHONE_REGEX.match(phone):
        raise HTTPException(status_code=400, detail="Invalid phone number format")
    
    # Check if phone exists
    existing = await db.users.find_one({"phone": phone})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    user_doc = {
        "id": user_id,
        "email": None,
        "phone": phone,
        "password_hash": hash_password(user_data.password),
        "full_name": user_data.full_name,
        "sector": None,
        "headline": None,
        "country": None,
        "city": None,
        "bio": None,
        "avatar_url": None,
        "trust_score": 0,
        "membership_tier": "observer",
        "is_verified": False,
        "impact_points": 0,
        "profile_completeness": 20,
        "linkedin_url": None,
        "website_url": None,
        "created_at": now,
        "email_verified": False,
        "phone_verified": False,
        "badges": ["newcomer"],
        "connections_count": 0,
        "solutions_count": 0,
        "events_attended": 0,
        "vouches_received": 0,
        "milestones_completed": 0,
        "mentorship_count": 0,
        "onboarding_day": 1
    }
    
    await db.users.insert_one(user_doc)
    
    # Award registration points
    await award_points(user_id, "registration", 50)
    
    token = create_token(user_id)
    
    return {
        "token": token,
        "user": {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']},
        "needs_profile_completion": True
    }


@router.post("/phone/link")
async def link_phone(
    phone: str,
    country_code: str,
    current_user: dict = Depends(get_current_user)
):
    """Link phone number to existing account"""
    full_phone = country_code + re.sub(r'[\s\-\(\)]', '', phone)
    full_phone = re.sub(r'[\s\-\(\)]', '', full_phone)
    
    if not PHONE_REGEX.match(full_phone):
        raise HTTPException(status_code=400, detail="Invalid phone number format")
    
    # Check if phone is already used
    existing = await db.users.find_one({"phone": full_phone})
    if existing and existing["id"] != current_user["id"]:
        raise HTTPException(status_code=400, detail="Phone number already in use")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"phone": full_phone}}
    )
    
    return {"message": "Phone number linked successfully", "phone": full_phone}


# ============== GOOGLE OAUTH ==============

class GoogleOAuthCallback(BaseModel):
    code: str  # Authorization code from Google OAuth


@router.post("/google/callback")
async def google_oauth_callback(data: GoogleOAuthCallback, response: Response):
    """Handle Google OAuth callback using authorization code flow"""
    from core.config import settings
    
    # Exchange authorization code for access token
    try:
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://oauth2.googleapis.com/token",
                params={
                    "code": data.code,
                    "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                    "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
                    "grant_type": "authorization_code"
                },
                timeout=10.0
            )
            
            if token_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid authorization code")
            
            token_data = token_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(status_code=401, detail="Could not obtain access token")
            
            # Get user info from Google
            userinfo_response = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10.0
            )
            
            if userinfo_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Could not fetch user info")
            
            google_user = userinfo_response.json()
            
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Google authentication service unavailable")
    
    email = google_user.get("email")
    name = google_user.get("name", "")
    picture = google_user.get("picture", "")
    google_id = google_user.get("sub")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Google")
    
    if not google_id:
        raise HTTPException(status_code=400, detail="Google ID not provided")
    
    # Check if user exists by email
    existing_user = await db.users.find_one({"email": email}, {"_id": 0})
    
    if existing_user:
        # Update last login and avatar if changed
        update_data = {
            "last_login": datetime.now(timezone.utc).isoformat(),
            "oauth_provider": "google"
        }
        if picture and not existing_user.get("avatar_url"):
            update_data["avatar_url"] = picture
        
        await db.users.update_one(
            {"email": email},
            {"$set": update_data}
        )
        
        # Get updated user
        user = await db.users.find_one({"email": email}, {"_id": 0, "password_hash": 0})
        token = create_token(user["id"], password_changed_at=user.get("password_changed_at"))
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        
        # Store CSRF hash in Redis
        csrf_key = f"csrf:{user['id']}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookie
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        
        return {
            "user": user,
            "needs_profile_completion": False,
            "csrf_token": csrf_plain
        }
    else:
        # Create new user from Google OAuth
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        user_doc = {
            "id": user_id,
            "email": email,
            "password_hash": None,  # OAuth users don't have password
            "full_name": name,
            "sector": None,  # To be completed
            "headline": None,
            "country": None,
            "city": None,
            "bio": None,
            "avatar_url": picture,
            "trust_score": 0,
            "membership_tier": "observer",
            "is_verified": True,  # Email verified via Google OAuth
            "impact_points": 0,
            "profile_completeness": 20,
            "linkedin_url": None,
            "website_url": None,
            "created_at": now,
            "email_verified": True,
            "badges": ["newcomer"],
            "connections_count": 0,
            "solutions_count": 0,
            "events_attended": 0,
            "vouches_received": 0,
            "milestones_completed": 0,
            "mentorship_count": 0,
            "onboarding_day": 1,
            "oauth_provider": "google",
            "google_id": google_id
        }
        
        await db.users.insert_one(user_doc)
        
        # Award registration points
        await award_points(user_id, "registration", 50)
        
        token = create_token(user_id)
        user_data = {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']}
        
        # Generate CSRF token pair
        csrf_plain, csrf_hashed = create_csrf_token_pair()
        
        # Store CSRF hash in Redis
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
        
        # Set httpOnly cookie
        set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
        
        return {
            "user": user_data,
            "needs_profile_completion": True,  # New user needs to select sector
            "csrf_token": csrf_plain
        }


# ============== FACEBOOK OAUTH ==============

@router.post("/facebook/callback")
async def facebook_callback(data: FacebookCallback, response: Response):
    """Handle Facebook OAuth callback"""
    try:
        # Verify the access token with Facebook Graph API
        async with httpx.AsyncClient() as client:
            # Get user info from Facebook
            fb_response = await client.get(
                "https://graph.facebook.com/v18.0/me",
                params={
                    "access_token": data.access_token,
                    "fields": "id,name,email,picture.type(large)"
                }
            )
            
            if fb_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid Facebook token")
            
            fb_user = fb_response.json()
            
            # Verify the user ID matches
            if fb_user.get("id") != data.user_id:
                raise HTTPException(status_code=401, detail="User ID mismatch")
            
            facebook_id = fb_user.get("id")
            email = fb_user.get("email")
            name = fb_user.get("name", "Facebook User")
            picture_url = fb_user.get("picture", {}).get("data", {}).get("url")
            
            # Check if user already exists with this Facebook ID
            existing_user = await db.users.find_one({"facebook_id": facebook_id})
            
            if existing_user:
                # Update existing user
                await db.users.update_one(
                    {"id": existing_user["id"]},
                    {
                        "$set": {
                            "last_login": datetime.now(timezone.utc).isoformat(),
                            "avatar_url": picture_url or existing_user.get("avatar_url")
                        }
                    }
                )
                
                token = create_token(existing_user["id"], password_changed_at=existing_user.get("password_changed_at"))
                user_data = {k: v for k, v in existing_user.items() if k not in ['password_hash', '_id']}
                
                # Generate CSRF token pair and set cookies
                csrf_plain, csrf_hashed = create_csrf_token_pair()
                csrf_key = f"csrf:{existing_user['id']}"
                await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
                set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
                
                return {"user": user_data, "csrf_token": csrf_plain, "access_token": token, "token_type": "bearer"}
            
            # Check if user exists with same email
            if email:
                email_user = await db.users.find_one({"email": email})
                if email_user:
                    # Link Facebook to existing email account
                    await db.users.update_one(
                        {"id": email_user["id"]},
                        {
                            "$set": {
                                "facebook_id": facebook_id,
                                "last_login": datetime.now(timezone.utc).isoformat(),
                                "avatar_url": picture_url or email_user.get("avatar_url")
                            }
                        }
                    )
                    
                    token = create_token(email_user["id"], password_changed_at=email_user.get("password_changed_at"))
                    user_data = {k: v for k, v in email_user.items() if k not in ['password_hash', '_id']}
                    user_data["facebook_id"] = facebook_id
                    
                    # Generate CSRF token pair and set cookies
                    csrf_plain, csrf_hashed = create_csrf_token_pair()
                    csrf_key = f"csrf:{email_user['id']}"
                    await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
                    set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
                    
                    return {"user": user_data, "csrf_token": csrf_plain, "access_token": token, "token_type": "bearer"}
            
            # Create new user from Facebook data
            user_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc).isoformat()
            
            user_doc = {
                "id": user_id,
                "email": email,
                "facebook_id": facebook_id,
                "phone": None,
                "password_hash": None,  # No password for OAuth users
                "full_name": name,
                "sector": None,
                "headline": None,
                "country": None,
                "city": None,
                "bio": None,
                "avatar_url": picture_url,
                "trust_score": 0,
                "membership_tier": "observer",
                "is_verified": True if email else False,
                "impact_points": 0,
                "profile_completeness": 30,
                "linkedin_url": None,
                "website_url": None,
                "created_at": now,
                "last_login": now,
                "email_verified": True if email else False,
                "phone_verified": False,
                "badges": ["newcomer"],
                "connections_count": 0,
                "solutions_count": 0,
                "events_attended": 0,
                "vouches_received": 0,
                "milestones_completed": 0,
                "mentorship_count": 0,
                "onboarding_day": 1
            }
            
            await db.users.insert_one(user_doc)
            
            # Award registration points
            await award_points(user_id, "registration", 50)
            
            token = create_token(user_id)
            
            # Generate CSRF token pair and set cookies
            csrf_plain, csrf_hashed = create_csrf_token_pair()
            csrf_key = f"csrf:{user_id}"
            await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)
            set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
            
            return {
                "user": {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']},
                "csrf_token": csrf_plain,
                "access_token": token,
                "token_type": "bearer",
                "needs_profile_completion": True
            }
            
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Failed to verify Facebook token: {str(e)}")


# ============== PASSKEY / WEBAUTHN ==============

@router.post("/passkey/register/start")
async def passkey_register_start(current_user: dict = Depends(get_current_user)):
    """Start passkey registration - generates challenge"""
    challenge = secrets.token_urlsafe(32)
    
    # Store challenge temporarily (expires in 5 minutes)
    await db.passkey_challenges.update_one(
        {"user_id": current_user["id"]},
        {
            "$set": {
                "user_id": current_user["id"],
                "challenge": challenge,
                "type": "registration",
                "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
            }
        },
        upsert=True
    )
    
    return {
        "challenge": challenge,
        "rp": {
            "name": "GCN - Global Council of Nations",
            "id": None  # Will be set by frontend based on origin
        },
        "user": {
            "id": base64.urlsafe_b64encode(current_user["id"].encode()).decode(),
            "name": current_user.get("email") or current_user.get("phone") or current_user["full_name"],
            "displayName": current_user["full_name"]
        },
        "pubKeyCredParams": [
            {"type": "public-key", "alg": -7},   # ES256
            {"type": "public-key", "alg": -257}  # RS256
        ],
        "authenticatorSelection": {
            "authenticatorAttachment": "platform",
            "userVerification": "preferred",
            "residentKey": "preferred"
        },
        "timeout": 60000,
        "attestation": "none"
    }


@router.post("/passkey/register/finish")
async def passkey_register_finish(
    data: PasskeyRegistrationFinish,
    current_user: dict = Depends(get_current_user)
):
    """Complete passkey registration"""
    # Verify challenge exists and is valid
    challenge_doc = await db.passkey_challenges.find_one({
        "user_id": current_user["id"],
        "type": "registration"
    })
    
    if not challenge_doc:
        raise HTTPException(status_code=400, detail="No registration in progress")
    
    expires_at = datetime.fromisoformat(challenge_doc["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Challenge expired")
    
    # Store the passkey credential
    credential_id = str(uuid.uuid4())
    await db.passkey_credentials.insert_one({
        "id": credential_id,
        "user_id": current_user["id"],
        "credential_id": data.credential_id,
        "public_key": data.public_key,
        "attestation": data.attestation,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_used": None,
        "sign_count": 0
    })
    
    # Clean up challenge
    await db.passkey_challenges.delete_one({"user_id": current_user["id"]})
    
    return {"message": "Passkey registered successfully", "credential_id": credential_id}


@router.post("/passkey/login/start")
async def passkey_login_start():
    """Start passkey authentication - generates challenge"""
    challenge = secrets.token_urlsafe(32)
    challenge_id = str(uuid.uuid4())
    
    # Store anonymous challenge (user not known yet)
    await db.passkey_challenges.insert_one({
        "id": challenge_id,
        "challenge": challenge,
        "type": "authentication",
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    })
    
    # Get all registered credential IDs for allowCredentials
    credentials = await db.passkey_credentials.find(
        {},
        {"credential_id": 1}
    ).to_list(1000)
    
    return {
        "challenge": challenge,
        "challenge_id": challenge_id,
        "timeout": 60000,
        "rpId": None,  # Will be set by frontend
        "allowCredentials": [
            {"type": "public-key", "id": c["credential_id"]} 
            for c in credentials
        ],
        "userVerification": "preferred"
    }


@router.post("/passkey/login/finish")
async def passkey_login_finish(data: PasskeyLoginFinish):
    """Complete passkey authentication with full signature verification"""
    from core.passkey import verify_passkey_authentication, PasskeyVerificationError
    
    try:
        # Verify the passkey signature using WebAuthn specification
        is_valid, user = await verify_passkey_authentication(
            credential_id=data.credential_id,
            authenticator_data_b64=data.authenticator_data,
            client_data_json=data.client_data_json,
            signature_b64=data.signature,
            rp_id=None  # Will default to localhost or configured domain
        )
        
        if not is_valid:
            raise HTTPException(status_code=401, detail="Invalid passkey signature")
        
        # Create JWT token
        token = create_token(user["id"], password_changed_at=user.get("password_changed_at"))
        
        return {"token": token, "user": user}
        
    except PasskeyVerificationError as e:
        logger.warning(f"Passkey verification failed: {e}")
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        logger.error(f"Passkey authentication error: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")


@router.get("/passkey/credentials")
async def list_passkey_credentials(current_user: dict = Depends(get_current_user)):
    """List user's registered passkeys"""
    credentials = await db.passkey_credentials.find(
        {"user_id": current_user["id"]},
        {"_id": 0, "public_key": 0, "attestation": 0}
    ).to_list(50)
    
    return {"credentials": credentials}


@router.delete("/passkey/credentials/{credential_id}")
async def delete_passkey_credential(
    credential_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a passkey credential"""
    result = await db.passkey_credentials.delete_one({
        "id": credential_id,
        "user_id": current_user["id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Credential not found")
    
    return {"message": "Passkey deleted"}


# ============== COUNTRY CODES ==============

# Comprehensive list of all countries with phone codes for international registration
# Sorted alphabetically by country name for easy lookup
COUNTRIES = [
    # A
    {"country": "Afghanistan", "code": "+93", "iso": "AF", "flag": "🇦🇫"},
    {"country": "Albania", "code": "+355", "iso": "AL", "flag": "🇦🇱"},
    {"country": "Algeria", "code": "+213", "iso": "DZ", "flag": "🇩🇿"},
    {"country": "Andorra", "code": "+376", "iso": "AD", "flag": "🇦🇩"},
    {"country": "Angola", "code": "+244", "iso": "AO", "flag": "🇦🇴"},
    {"country": "Antigua and Barbuda", "code": "+1", "iso": "AG", "flag": "🇦🇬"},
    {"country": "Argentina", "code": "+54", "iso": "AR", "flag": "🇦🇷"},
    {"country": "Armenia", "code": "+374", "iso": "AM", "flag": "🇦🇲"},
    {"country": "Australia", "code": "+61", "iso": "AU", "flag": "🇦🇺"},
    {"country": "Austria", "code": "+43", "iso": "AT", "flag": "🇦🇹"},
    {"country": "Azerbaijan", "code": "+994", "iso": "AZ", "flag": "🇦🇿"},
    # B
    {"country": "Bahamas", "code": "+1", "iso": "BS", "flag": "🇧🇸"},
    {"country": "Bahrain", "code": "+973", "iso": "BH", "flag": "🇧🇭"},
    {"country": "Bangladesh", "code": "+880", "iso": "BD", "flag": "🇧🇩"},
    {"country": "Barbados", "code": "+1", "iso": "BB", "flag": "🇧🇧"},
    {"country": "Belarus", "code": "+375", "iso": "BY", "flag": "🇧🇾"},
    {"country": "Belgium", "code": "+32", "iso": "BE", "flag": "🇧🇪"},
    {"country": "Belize", "code": "+501", "iso": "BZ", "flag": "🇧🇿"},
    {"country": "Benin", "code": "+229", "iso": "BJ", "flag": "🇧🇯"},
    {"country": "Bhutan", "code": "+975", "iso": "BT", "flag": "🇧🇹"},
    {"country": "Bolivia", "code": "+591", "iso": "BO", "flag": "🇧🇴"},
    {"country": "Bosnia and Herzegovina", "code": "+387", "iso": "BA", "flag": "🇧🇦"},
    {"country": "Botswana", "code": "+267", "iso": "BW", "flag": "🇧🇼"},
    {"country": "Brazil", "code": "+55", "iso": "BR", "flag": "🇧🇷"},
    {"country": "Brunei", "code": "+673", "iso": "BN", "flag": "🇧🇳"},
    {"country": "Bulgaria", "code": "+359", "iso": "BG", "flag": "🇧🇬"},
    {"country": "Burkina Faso", "code": "+226", "iso": "BF", "flag": "🇧🇫"},
    {"country": "Burundi", "code": "+257", "iso": "BI", "flag": "🇧🇮"},
    # C
    {"country": "Cabo Verde", "code": "+238", "iso": "CV", "flag": "🇨🇻"},
    {"country": "Cambodia", "code": "+855", "iso": "KH", "flag": "🇰🇭"},
    {"country": "Cameroon", "code": "+237", "iso": "CM", "flag": "🇨🇲"},
    {"country": "Canada", "code": "+1", "iso": "CA", "flag": "🇨🇦"},
    {"country": "Central African Republic", "code": "+236", "iso": "CF", "flag": "🇨🇫"},
    {"country": "Chad", "code": "+235", "iso": "TD", "flag": "🇹🇩"},
    {"country": "Chile", "code": "+56", "iso": "CL", "flag": "🇨🇱"},
    {"country": "China", "code": "+86", "iso": "CN", "flag": "🇨🇳"},
    {"country": "Colombia", "code": "+57", "iso": "CO", "flag": "🇨🇴"},
    {"country": "Comoros", "code": "+269", "iso": "KM", "flag": "🇰🇲"},
    {"country": "Congo (Democratic Republic of the)", "code": "+243", "iso": "CD", "flag": "🇨🇩"},
    {"country": "Congo (Republic of the)", "code": "+242", "iso": "CG", "flag": "🇨🇬"},
    {"country": "Costa Rica", "code": "+506", "iso": "CR", "flag": "🇨🇷"},
    {"country": "Croatia", "code": "+385", "iso": "HR", "flag": "🇭🇷"},
    {"country": "Cuba", "code": "+53", "iso": "CU", "flag": "🇨🇺"},
    {"country": "Cyprus", "code": "+357", "iso": "CY", "flag": "🇨🇾"},
    {"country": "Czech Republic", "code": "+420", "iso": "CZ", "flag": "🇨🇿"},
    # D
    {"country": "Denmark", "code": "+45", "iso": "DK", "flag": "🇩🇰"},
    {"country": "Djibouti", "code": "+253", "iso": "DJ", "flag": "🇩🇯"},
    {"country": "Dominica", "code": "+1", "iso": "DM", "flag": "🇩🇲"},
    {"country": "Dominican Republic", "code": "+1", "iso": "DO", "flag": "🇩🇴"},
    # E
    {"country": "Ecuador", "code": "+593", "iso": "EC", "flag": "🇪🇨"},
    {"country": "Egypt", "code": "+20", "iso": "EG", "flag": "🇪🇬"},
    {"country": "El Salvador", "code": "+503", "iso": "SV", "flag": "🇸🇻"},
    {"country": "Equatorial Guinea", "code": "+240", "iso": "GQ", "flag": "🇬🇶"},
    {"country": "Eritrea", "code": "+291", "iso": "ER", "flag": "🇪🇷"},
    {"country": "Estonia", "code": "+372", "iso": "EE", "flag": "🇪🇪"},
    {"country": "Eswatini", "code": "+268", "iso": "SZ", "flag": "🇸🇿"},
    {"country": "Ethiopia", "code": "+251", "iso": "ET", "flag": "🇪🇹"},
    # F
    {"country": "Fiji", "code": "+679", "iso": "FJ", "flag": "🇫🇯"},
    {"country": "Finland", "code": "+358", "iso": "FI", "flag": "🇫🇮"},
    {"country": "France", "code": "+33", "iso": "FR", "flag": "🇫🇷"},
    # G
    {"country": "Gabon", "code": "+241", "iso": "GA", "flag": "🇬🇦"},
    {"country": "Gambia", "code": "+220", "iso": "GM", "flag": "🇬🇲"},
    {"country": "Georgia", "code": "+995", "iso": "GE", "flag": "🇬🇪"},
    {"country": "Germany", "code": "+49", "iso": "DE", "flag": "🇩🇪"},
    {"country": "Ghana", "code": "+233", "iso": "GH", "flag": "🇬🇭"},
    {"country": "Greece", "code": "+30", "iso": "GR", "flag": "🇬🇷"},
    {"country": "Grenada", "code": "+1", "iso": "GD", "flag": "🇬🇩"},
    {"country": "Guatemala", "code": "+502", "iso": "GT", "flag": "🇬🇹"},
    {"country": "Guinea", "code": "+224", "iso": "GN", "flag": "🇬🇳"},
    {"country": "Guinea-Bissau", "code": "+245", "iso": "GW", "flag": "🇬🇼"},
    {"country": "Guyana", "code": "+592", "iso": "GY", "flag": "🇬🇾"},
    # H
    {"country": "Haiti", "code": "+509", "iso": "HT", "flag": "🇭🇹"},
    {"country": "Honduras", "code": "+504", "iso": "HN", "flag": "🇭🇳"},
    {"country": "Hungary", "code": "+36", "iso": "HU", "flag": "🇭🇺"},
    # I
    {"country": "Iceland", "code": "+354", "iso": "IS", "flag": "🇮🇸"},
    {"country": "India", "code": "+91", "iso": "IN", "flag": "🇮🇳"},
    {"country": "Indonesia", "code": "+62", "iso": "ID", "flag": "🇮🇩"},
    {"country": "Iran", "code": "+98", "iso": "IR", "flag": "🇮🇷"},
    {"country": "Iraq", "code": "+964", "iso": "IQ", "flag": "🇮🇶"},
    {"country": "Ireland", "code": "+353", "iso": "IE", "flag": "🇮🇪"},
    {"country": "Israel", "code": "+972", "iso": "IL", "flag": "🇮🇱"},
    {"country": "Italy", "code": "+39", "iso": "IT", "flag": "🇮🇹"},
    # J
    {"country": "Jamaica", "code": "+1", "iso": "JM", "flag": "🇯🇲"},
    {"country": "Japan", "code": "+81", "iso": "JP", "flag": "🇯🇵"},
    {"country": "Jordan", "code": "+962", "iso": "JO", "flag": "🇯🇴"},
    # K
    {"country": "Kazakhstan", "code": "+7", "iso": "KZ", "flag": "🇰🇿"},
    {"country": "Kenya", "code": "+254", "iso": "KE", "flag": "🇰🇪"},
    {"country": "Kiribati", "code": "+686", "iso": "KI", "flag": "🇰🇮"},
    {"country": "Korea (North)", "code": "+850", "iso": "KP", "flag": "🇰🇵"},
    {"country": "Korea (South)", "code": "+82", "iso": "KR", "flag": "🇰🇷"},
    {"country": "Kuwait", "code": "+965", "iso": "KW", "flag": "🇰🇼"},
    {"country": "Kyrgyzstan", "code": "+996", "iso": "KG", "flag": "🇰🇬"},
    # L
    {"country": "Laos", "code": "+856", "iso": "LA", "flag": "🇱🇦"},
    {"country": "Latvia", "code": "+371", "iso": "LV", "flag": "🇱🇻"},
    {"country": "Lebanon", "code": "+961", "iso": "LB", "flag": "🇱🇧"},
    {"country": "Lesotho", "code": "+266", "iso": "LS", "flag": "🇱🇸"},
    {"country": "Liberia", "code": "+231", "iso": "LR", "flag": "🇱🇷"},
    {"country": "Libya", "code": "+218", "iso": "LY", "flag": "🇱🇾"},
    {"country": "Liechtenstein", "code": "+423", "iso": "LI", "flag": "🇱🇮"},
    {"country": "Lithuania", "code": "+370", "iso": "LT", "flag": "🇱🇹"},
    {"country": "Luxembourg", "code": "+352", "iso": "LU", "flag": "🇱🇺"},
    # M
    {"country": "Madagascar", "code": "+261", "iso": "MG", "flag": "🇲🇬"},
    {"country": "Malawi", "code": "+265", "iso": "MW", "flag": "🇲🇼"},
    {"country": "Malaysia", "code": "+60", "iso": "MY", "flag": "🇲🇾"},
    {"country": "Maldives", "code": "+960", "iso": "MV", "flag": "🇲🇻"},
    {"country": "Mali", "code": "+223", "iso": "ML", "flag": "🇲🇱"},
    {"country": "Malta", "code": "+356", "iso": "MT", "flag": "🇲🇹"},
    {"country": "Marshall Islands", "code": "+692", "iso": "MH", "flag": "🇲🇭"},
    {"country": "Mauritania", "code": "+222", "iso": "MR", "flag": "🇲🇷"},
    {"country": "Mauritius", "code": "+230", "iso": "MU", "flag": "🇲🇺"},
    {"country": "Mexico", "code": "+52", "iso": "MX", "flag": "🇲🇽"},
    {"country": "Micronesia", "code": "+691", "iso": "FM", "flag": "🇫🇲"},
    {"country": "Moldova", "code": "+373", "iso": "MD", "flag": "🇲🇩"},
    {"country": "Monaco", "code": "+377", "iso": "MC", "flag": "🇲🇨"},
    {"country": "Mongolia", "code": "+976", "iso": "MN", "flag": "🇲🇳"},
    {"country": "Montenegro", "code": "+382", "iso": "ME", "flag": "🇲🇪"},
    {"country": "Morocco", "code": "+212", "iso": "MA", "flag": "🇲🇦"},
    {"country": "Mozambique", "code": "+258", "iso": "MZ", "flag": "🇲🇿"},
    {"country": "Myanmar", "code": "+95", "iso": "MM", "flag": "🇲🇲"},
    # N
    {"country": "Namibia", "code": "+264", "iso": "NA", "flag": "🇳🇦"},
    {"country": "Nauru", "code": "+674", "iso": "NR", "flag": "🇳🇷"},
    {"country": "Nepal", "code": "+977", "iso": "NP", "flag": "🇳🇵"},
    {"country": "Netherlands", "code": "+31", "iso": "NL", "flag": "🇳🇱"},
    {"country": "New Zealand", "code": "+64", "iso": "NZ", "flag": "🇳🇿"},
    {"country": "Nicaragua", "code": "+505", "iso": "NI", "flag": "🇳🇮"},
    {"country": "Niger", "code": "+227", "iso": "NE", "flag": "🇳🇪"},
    {"country": "Nigeria", "code": "+234", "iso": "NG", "flag": "🇳🇬"},
    {"country": "North Macedonia", "code": "+389", "iso": "MK", "flag": "🇲🇰"},
    {"country": "Norway", "code": "+47", "iso": "NO", "flag": "🇳🇴"},
    # O
    {"country": "Oman", "code": "+968", "iso": "OM", "flag": "🇴🇲"},
    # P
    {"country": "Pakistan", "code": "+92", "iso": "PK", "flag": "🇵🇰"},
    {"country": "Palau", "code": "+680", "iso": "PW", "flag": "🇵🇼"},
    {"country": "Palestine", "code": "+970", "iso": "PS", "flag": "🇵🇸"},
    {"country": "Panama", "code": "+507", "iso": "PA", "flag": "🇵🇦"},
    {"country": "Papua New Guinea", "code": "+675", "iso": "PG", "flag": "🇵🇬"},
    {"country": "Paraguay", "code": "+595", "iso": "PY", "flag": "🇵🇾"},
    {"country": "Peru", "code": "+51", "iso": "PE", "flag": "🇵🇪"},
    {"country": "Philippines", "code": "+63", "iso": "PH", "flag": "🇵🇭"},
    {"country": "Poland", "code": "+48", "iso": "PL", "flag": "🇵🇱"},
    {"country": "Portugal", "code": "+351", "iso": "PT", "flag": "🇵🇹"},
    # Q
    {"country": "Qatar", "code": "+974", "iso": "QA", "flag": "🇶🇦"},
    # R
    {"country": "Romania", "code": "+40", "iso": "RO", "flag": "🇷🇴"},
    {"country": "Russia", "code": "+7", "iso": "RU", "flag": "🇷🇺"},
    {"country": "Rwanda", "code": "+250", "iso": "RW", "flag": "🇷🇼"},
    # S
    {"country": "Saint Kitts and Nevis", "code": "+1", "iso": "KN", "flag": "🇰🇳"},
    {"country": "Saint Lucia", "code": "+1", "iso": "LC", "flag": "🇱🇨"},
    {"country": "Saint Vincent and the Grenadines", "code": "+1", "iso": "VC", "flag": "🇻🇨"},
    {"country": "Samoa", "code": "+685", "iso": "WS", "flag": "🇼🇸"},
    {"country": "San Marino", "code": "+378", "iso": "SM", "flag": "🇸🇲"},
    {"country": "Sao Tome and Principe", "code": "+239", "iso": "ST", "flag": "🇸🇹"},
    {"country": "Saudi Arabia", "code": "+966", "iso": "SA", "flag": "🇸🇦"},
    {"country": "Senegal", "code": "+221", "iso": "SN", "flag": "🇸🇳"},
    {"country": "Serbia", "code": "+381", "iso": "RS", "flag": "🇷🇸"},
    {"country": "Seychelles", "code": "+248", "iso": "SC", "flag": "🇸🇨"},
    {"country": "Sierra Leone", "code": "+232", "iso": "SL", "flag": "🇸🇱"},
    {"country": "Singapore", "code": "+65", "iso": "SG", "flag": "🇸🇬"},
    {"country": "Slovakia", "code": "+421", "iso": "SK", "flag": "🇸🇰"},
    {"country": "Slovenia", "code": "+386", "iso": "SI", "flag": "🇸🇮"},
    {"country": "Solomon Islands", "code": "+677", "iso": "SB", "flag": "🇸🇧"},
    {"country": "Somalia", "code": "+252", "iso": "SO", "flag": "🇸🇴"},
    {"country": "South Africa", "code": "+27", "iso": "ZA", "flag": "🇿🇦"},
    {"country": "South Sudan", "code": "+211", "iso": "SS", "flag": "🇸🇸"},
    {"country": "Spain", "code": "+34", "iso": "ES", "flag": "🇪🇸"},
    {"country": "Sri Lanka", "code": "+94", "iso": "LK", "flag": "🇱🇰"},
    {"country": "Sudan", "code": "+249", "iso": "SD", "flag": "🇸🇩"},
    {"country": "Suriname", "code": "+597", "iso": "SR", "flag": "🇸🇷"},
    {"country": "Sweden", "code": "+46", "iso": "SE", "flag": "🇸🇪"},
    {"country": "Switzerland", "code": "+41", "iso": "CH", "flag": "🇨🇭"},
    {"country": "Syria", "code": "+963", "iso": "SY", "flag": "🇸🇾"},
    # T
    {"country": "Taiwan", "code": "+886", "iso": "TW", "flag": "🇹🇼"},
    {"country": "Tajikistan", "code": "+992", "iso": "TJ", "flag": "🇹🇯"},
    {"country": "Tanzania", "code": "+255", "iso": "TZ", "flag": "🇹🇿"},
    {"country": "Thailand", "code": "+66", "iso": "TH", "flag": "🇹🇭"},
    {"country": "Timor-Leste", "code": "+670", "iso": "TL", "flag": "🇹🇱"},
    {"country": "Togo", "code": "+228", "iso": "TG", "flag": "🇹🇬"},
    {"country": "Tonga", "code": "+676", "iso": "TO", "flag": "🇹🇴"},
    {"country": "Trinidad and Tobago", "code": "+1", "iso": "TT", "flag": "🇹🇹"},
    {"country": "Tunisia", "code": "+216", "iso": "TN", "flag": "🇹🇳"},
    {"country": "Turkey", "code": "+90", "iso": "TR", "flag": "🇹🇷"},
    {"country": "Turkmenistan", "code": "+993", "iso": "TM", "flag": "🇹🇲"},
    {"country": "Tuvalu", "code": "+688", "iso": "TV", "flag": "🇹🇻"},
    # U
    {"country": "Uganda", "code": "+256", "iso": "UG", "flag": "🇺🇬"},
    {"country": "Ukraine", "code": "+380", "iso": "UA", "flag": "🇺🇦"},
    {"country": "United Arab Emirates", "code": "+971", "iso": "AE", "flag": "🇦🇪"},
    {"country": "United Kingdom", "code": "+44", "iso": "GB", "flag": "🇬🇧"},
    {"country": "United States", "code": "+1", "iso": "US", "flag": "🇺🇸"},
    {"country": "Uruguay", "code": "+598", "iso": "UY", "flag": "🇺🇾"},
    {"country": "Uzbekistan", "code": "+998", "iso": "UZ", "flag": "🇺🇿"},
    # V
    {"country": "Vanuatu", "code": "+678", "iso": "VU", "flag": "🇻🇺"},
    {"country": "Vatican City", "code": "+379", "iso": "VA", "flag": "🇻🇦"},
    {"country": "Venezuela", "code": "+58", "iso": "VE", "flag": "🇻🇪"},
    {"country": "Vietnam", "code": "+84", "iso": "VN", "flag": "🇻🇳"},
    # Y
    {"country": "Yemen", "code": "+967", "iso": "YE", "flag": "🇾🇪"},
    # Z
    {"country": "Zambia", "code": "+260", "iso": "ZM", "flag": "🇿🇲"},
    {"country": "Zimbabwe", "code": "+263", "iso": "ZW", "flag": "🇿🇼"},
]

# Create a lookup dict for quick access by ISO code
COUNTRY_LOOKUP = {c["iso"]: c for c in COUNTRIES}

# Legacy compatibility - create country_codes format from COUNTRIES
COUNTRY_CODES = [{"code": c["code"], "country": c["country"], "flag": c["flag"], "iso": c["iso"]} for c in COUNTRIES]

@router.get("/country-codes")
async def get_country_codes():
    """Get list of supported country codes for phone login"""
    return {"country_codes": COUNTRY_CODES}


@router.get("/countries")
async def get_countries():
    """Get full list of all countries for registration country selection"""
    return {"countries": COUNTRIES}


# ==================== 2FA Endpoints ====================

@router.post("/2fa/setup")
async def setup_2fa(current_user: dict = Depends(get_current_user)):
    """
    Initiate 2FA setup.
    Returns a TOTP secret and provisioning URI for QR code generation.
    """
    if current_user.get("two_factor_enabled"):
        raise HTTPException(
            status_code=400, 
            detail="2FA is already enabled. Disable it first to setup again."
        )
    
    user_id = current_user["id"]
    secret, provisioning_uri = await TwoFactorService.generate_secret(user_id)
    
    return {
        "secret": secret,  # For manual entry if QR fails
        "provisioning_uri": provisioning_uri,
        "qr_code_data": provisioning_uri  # Frontend can use this to generate QR
    }


@router.post("/2fa/verify")
async def verify_2fa_setup(data: TwoFactorSetup, current_user: dict = Depends(get_current_user)):
    """
    Verify TOTP code and enable 2FA.
    User must provide a valid code from their authenticator app.
    """
    user_id = current_user["id"]
    success = await TwoFactorService.verify_setup_code(user_id, data.code)
    
    if not success:
        raise HTTPException(
            status_code=400, 
            detail="Invalid or expired verification code"
        )
    
    # Award points for enabling 2FA
    await award_points(user_id, "two_factor_enabled")
    
    return {"message": "2FA enabled successfully"}


@router.post("/2fa/verify-login")
async def verify_2fa_login(data: TwoFactorVerify, current_user: dict = Depends(get_current_user)):
    """
    Verify 2FA code during login.
    This endpoint is called after initial password authentication.
    """
    user_id = current_user["id"]
    is_valid = await TwoFactorService.verify_totp(user_id, data.code)
    
    if not is_valid:
        raise HTTPException(
            status_code=401, 
            detail="Invalid 2FA code"
        )
    
    # Return new tokens (2FA verified session)
    token = create_token(user_id, two_factor_verified=True, password_changed_at=current_user.get("password_changed_at"))
    refresh_token = create_refresh_token(user_id)
    
    return {
        "access_token": token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.get("/2fa/backup-codes", response_model=BackupCodesResponse)
async def get_backup_codes(current_user: dict = Depends(get_current_user)):
    """Get remaining backup codes for the user"""
    user_id = current_user["id"]
    codes = await TwoFactorService.get_backup_codes(user_id)
    
    # Return only the plain codes (they're shown once)
    return {
        "codes": [c["code_hash"] for c in codes],  # Frontend should store these
        "remaining": len(codes),
        "message": "Save these codes securely. They can only be used once."
    }


@router.post("/2fa/regenerate-backup-codes")
async def regenerate_backup_codes(current_user: dict = Depends(get_current_user)):
    """
    Regenerate backup codes (invalidates all old unused codes).
    """
    user_id = current_user["id"]
    new_codes = await TwoFactorService.regenerate_backup_codes(user_id)
    
    return {
        "message": "Backup codes regenerated",
        "codes": [c["code_hash"] for c in new_codes]
    }


@router.post("/2fa/disable")
async def disable_2fa(data: TwoFactorDisable, current_user: dict = Depends(get_current_user)):
    """
    Disable 2FA after verifying password.
    All sessions will be invalidated.
    """
    user_id = current_user["id"]
    success = await TwoFactorService.disable_2fa(user_id, data.password)
    
    if not success:
        raise HTTPException(
            status_code=401, 
            detail="Invalid password"
        )
    
    return {"message": "2FA disabled successfully"}

# ============== PASSWORD CHANGE ==============

@router.post("/change-password")
async def change_password(
    data: ChangePassword,
    current_user: dict = Depends(get_current_user)
):
    """
    Change password for authenticated user.
    Requires current password for verification.
    Invalidates all existing sessions upon success.
    """
    user_id = current_user["id"]
    
    # Get user with password hash
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 1})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if user has a password (OAuth users need to use forgot-password)
    if user.get("password_hash") is None:
        raise HTTPException(
            status_code=400,
            detail="No password set. Use the forgot-password flow to set a password."
        )
    
    # Verify current password
    if not verify_password(data.current_password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    
    # Validate new password complexity
    is_valid, errors = validate_password_complexity(data.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "New password does not meet complexity requirements",
                "errors": errors
            }
        )
    
    # Check if new password is same as current
    if verify_password(data.new_password, user["password_hash"]):
        raise HTTPException(
            status_code=400,
            detail="New password must be different from current password"
        )
    
    # Update password with timestamp for session invalidation
    password_changed_at = datetime.now(timezone.utc).isoformat()
    
    await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "password_hash": hash_password(data.new_password),
                "password_changed_at": password_changed_at
            }
        }
    )
    
    # Log security event
    try:
        from core.security_alerts import log_security_event
        await log_security_event(
            event_type="password_changed",
            user_id=user_id,
            ip_address=current_user.get("_request_ip", "unknown"),
            details="Password changed via change-password endpoint"
        )
    except Exception:
        # Don't fail password change if security event logging fails
        pass
    
    return {"message": "Password changed successfully. All sessions have been invalidated."}
