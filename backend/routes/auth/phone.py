"""Phone-number based authentication: login, register, link."""
from datetime import datetime, timezone
import re
import uuid

from fastapi import Depends, HTTPException, Request, Response
from pymongo.errors import DuplicateKeyError

from core.auth import (
    get_current_user,
    hash_password,
    verify_password,
    create_token,
    create_refresh_token,
    create_csrf_token_pair,
    set_secure_cookie,
    set_csrf_cookie,
)
from core.cache import cache_manager
from core.database import db
from core.gamification import award_points

from ._handlers import router, PhoneLogin, PhoneRegister, PHONE_REGEX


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
async def phone_register(user_data: PhoneRegister, response: Response):
    """Register with phone number - sets httpOnly cookies."""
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
    
    try:
        await db.users.insert_one(user_doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    # Award registration points
    await award_points(user_id, "registration", 50)
    
    token = create_token(user_id, two_factor_verified=True)
    refresh = create_refresh_token(user_id)

    # Generate CSRF token pair
    csrf_plain, csrf_hashed = create_csrf_token_pair()
    if cache_manager.is_available:
        csrf_key = f"csrf:{user_id}"
        await cache_manager.redis.setex(csrf_key, 86400 * 7, csrf_hashed)

    # Set httpOnly cookies
    set_secure_cookie(response, "gcn_token", token, max_age=86400 * 7)
    set_secure_cookie(response, "refresh_token", refresh, max_age=86400 * 7)
    set_csrf_cookie(response, csrf_plain, max_age=86400 * 7)

    return {
        "user": {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']},
        "csrf_token": csrf_plain,
        "access_token": token,
        "refresh_token": refresh,
        "token_type": "bearer",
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

