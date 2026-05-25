"""
Authentication utilities for GCN Backend
"""
from fastapi import HTTPException, Header, Request, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional
import jwt
import bcrypt
import os
import logging
import secrets
import hashlib
import hmac

from core.database import db, JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRATION_HOURS
from core.cache import cache_manager

logger = logging.getLogger(__name__)

# Security: Explicit bcrypt rounds (minimum 12)
BCRYPT_ROUNDS = 12

# Separate secrets for access and refresh tokens (defense in depth)
# Refresh tokens have longer lifespan, so use a different secret
JWT_REFRESH_SECRET = os.environ.get('JWT_REFRESH_SECRET', None)
if not JWT_REFRESH_SECRET:
    # Fallback to main secret if refresh secret not set (with warning)
    logger.warning("JWT_REFRESH_SECRET not set - using same secret for refresh tokens (not recommended for production)")
    JWT_REFRESH_SECRET = JWT_SECRET


def hash_password(password: str) -> str:
    """Hash password with explicit work factor"""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode()


def validate_password_complexity(password: str) -> tuple[bool, list[str]]:
    """
    Validate password meets complexity requirements.
    
    Requirements:
    - Minimum 8 characters
    - At least one lowercase letter
    - At least one uppercase letter
    - At least one digit
    - At least one special character (@$!%*?&)
    
    Returns:
        (is_valid, list_of_errors)
    """
    errors = []
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    
    if not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")
    
    if not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")
    
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one number")
    
    if not any(c in '@$!%*?&' for c in password):
        errors.append("Password must contain at least one special character (@$!%*?&)")
    
    return len(errors) == 0, errors


def create_refresh_token(user_id: str) -> str:
    """Create a refresh token for token rotation using separate secret"""
    payload = {
        "user_id": user_id,
        "type": "refresh",
        "refresh_id": secrets.token_urlsafe(32),
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_REFRESH_SECRET, algorithm=JWT_ALGORITHM)


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_token(user_id: str, two_factor_verified: bool = False, password_changed_at: Optional[str] = None) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "user_id": user_id,
        "exp": now + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": now,
        "2fa_verified": two_factor_verified,
        "pwd_changed_at": password_changed_at
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def get_current_user(
    authorization: str = Header(None),
    request: Request = None
) -> dict:
    """Validate JWT and return current user. Supports both Authorization header and httpOnly cookie."""
    token = None
    
    # Try Authorization header first
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "")
    # Fallback to httpOnly cookie
    elif request:
        token = request.cookies.get("gcn_token")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Check if token is blacklisted (logout)
    if cache_manager.is_available:
        from core.cache import CacheKeys
        cache_keys = CacheKeys()
        if await cache_keys.is_token_blacklisted(token):
            raise HTTPException(status_code=401, detail="Token has been revoked")
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Check if user is banned
        if user.get("is_banned", False):
            raise HTTPException(
                status_code=403,
                detail="Your account has been suspended. Contact support for details."
            )
        
        # Check if password was changed after token issuance
        token_pwd_changed = payload.get("pwd_changed_at")
        db_pwd_changed = user.get("password_changed_at")
        
        if db_pwd_changed is not None and token_pwd_changed != db_pwd_changed:
            # Password was changed after token issuance (or token lacks the claim)
            raise HTTPException(
                status_code=401,
                detail="Your password was changed. Please log in again."
            )
        
        # Add token metadata to user dict for downstream use
        user["_token_payload"] = payload
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user_optional(
    authorization: str = Header(None),
    request: Request = None
):
    """Same as get_current_user but returns None if not authenticated (no exception)."""
    try:
        return await get_current_user(authorization=authorization, request=request)
    except HTTPException:
        return None


async def get_current_user_2fa_verified(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Dependency that ensures user has passed 2FA verification.
    Use this for sensitive operations that require 2FA.
    """
    user_id = current_user["id"]
    
    # Check if user has 2FA enabled
    if current_user.get("two_factor_enabled", False):
        # Check if current token has 2FA verified flag
        payload = current_user.get("_token_payload", {})
        if not payload.get("2fa_verified", False):
            raise HTTPException(
                status_code=403,
                detail="2FA verification required for this action"
            )
    
    return current_user


def calculate_trust_score(user: dict) -> int:
    """
    Calculate trust score based on user activity.
    
    Score components:
    - Vouches received: 10 points each
    - Events attended: 3 points each
    - Solutions created: 8 points each
    - Milestones completed: 5 points each
    - Mentorship activities: 7 points each
    - Verified status: 1.5x multiplier
    
    Args:
        user: User document from database
        
    Returns:
        Trust score integer
    """
    score = 0
    score += user.get('vouches_received', 0) * 10
    score += user.get('events_attended', 0) * 3
    score += user.get('solutions_count', 0) * 8
    score += user.get('milestones_completed', 0) * 5
    score += user.get('mentorship_count', 0) * 7
    
    # Verified users get a 1.5x multiplier
    if user.get('is_verified'):
        score = int(score * 1.5)
    
    return score


def get_trust_tier(score: int) -> str:
    """
    Determine trust tier based on trust score.
    
    Tier thresholds:
    - Council: 500+ points
    - Gold: 200-499 points
    - Silver: 100-199 points
    - Bronze: 0-99 points
    
    Args:
        score: Trust score integer
        
    Returns:
        Tier name string
    """
    if score >= 500:
        return "council"
    elif score >= 200:
        return "gold"
    elif score >= 100:
        return "silver"
    return "bronze"


def set_secure_cookie(response, key: str, value: str, max_age: int = 86400 * 7):
    """
    Set a secure httpOnly cookie on the response.
    
    Args:
        response: FastAPI Response object
        key: Cookie name
        value: Cookie value
        max_age: Cookie max age in seconds (default 7 days)
    """
    from fastapi import Response
    response.set_cookie(
        key=key,
        value=value,
        max_age=max_age,
        httponly=True,
        secure=True,
        samesite="lax"
    )


def unset_secure_cookie(response, key: str):
    """
    Remove a cookie from the response.
    
    Args:
        response: FastAPI Response object
        key: Cookie name to remove
    """
    response.delete_cookie(key=key)


def set_csrf_cookie(response, value: str, max_age: int = 86400 * 7):
    """
    Set a readable CSRF token cookie (not httpOnly, so JS can read it).
    
    Args:
        response: FastAPI Response object
        value: CSRF token value
        max_age: Cookie max age in seconds (default 7 days)
    """
    from fastapi import Response
    response.set_cookie(
        key="gcn_csrf_token",
        value=value,
        max_age=max_age,
        httponly=False,  # Allow JS to read for X-CSRF-Token header
        secure=True,
        samesite="lax"
    )


def create_csrf_token_pair() -> tuple[str, str]:
    """
    Create a CSRF token pair (plain and hashed).
    
    Returns:
        (plain_token, hashed_token) tuple
    """
    plain = secrets.token_urlsafe(32)
    hashed = hashlib.sha256(plain.encode()).hexdigest()
    return plain, hashed


def generate_csrf_token() -> str:
    """
    Generate a simple CSRF token string.
    """
    return secrets.token_urlsafe(32)


def validate_csrf_token(plain_token: str, stored_hash: str) -> bool:
    """
    Validate a CSRF token against a stored hash using constant-time comparison.
    """
    if not plain_token or not stored_hash:
        return False
    computed_hash = hashlib.sha256(plain_token.encode()).hexdigest()
    if isinstance(stored_hash, bytes):
        stored_hash = stored_hash.decode('utf-8')
    return hmac.compare_digest(computed_hash, stored_hash)


async def get_current_moderator(request=None, token: str = None):
    """Get current user and verify they have moderator/admin privileges"""
    from core.database import db
    user = await get_current_user(request, token)
    if not user.get("is_admin") and user.get("membership_tier") not in ("gold", "platinum"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Moderator access required")
    return user
