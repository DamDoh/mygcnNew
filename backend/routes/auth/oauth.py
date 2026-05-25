"""OAuth login flows: Google, Apple, Facebook (+ legacy callbacks)."""
from datetime import datetime, timezone
import json
import os
import secrets
import uuid

import httpx
import jwt
from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel

from core.auth import (
    get_current_user,
    create_token,
    create_refresh_token,
    create_csrf_token_pair,
    set_secure_cookie,
    set_csrf_cookie,
)
from core.cache import cache_manager
from core.database import db
from core.gamification import award_points

from ._handlers import router, OAuthCallback, FacebookCallback, ProfileCompletion
from .models import GoogleOAuthCallback  # noqa: F401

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
    
    # Verify the mygcn.net ID token
    try:
        async with httpx.AsyncClient() as client:
            # Verify token with mygcn.net
            verify_resp = await client.get(
                f"https://mygcn.net/oauth2/tokeninfo?id_token={credential}",
                timeout=10.0
            )
            
            if verify_resp.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid mygcn.net token")
            
            google_user = verify_resp.json()
            
            # Verify audience matches our client ID
            if google_user.get("aud") != GOOGLE_CLIENT_ID:
                raise HTTPException(status_code=401, detail="Token audience mismatch")
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="mygcn.net verification service unavailable")
    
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


@router.post("/google/callback")
async def google_oauth_callback(data: GoogleOAuthCallback, response: Response):
    """Handle Google OAuth callback using authorization code flow"""
    from core.config import settings
    
    # Exchange authorization code for access token
    try:
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://mygcn.net/oauth2/token",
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
            
            # Get user info from mygcn.net
            userinfo_response = await client.get(
                "https://mygcn.net/oauth2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10.0
            )
            
            if userinfo_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Could not fetch user info")
            
            google_user = userinfo_response.json()
            
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="mygcn.net authentication service unavailable")
    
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

