"""WebAuthn / Passkey endpoints (register start/finish, login start/finish)."""
from datetime import datetime, timezone, timedelta
import base64
import logging
import secrets
import uuid

from fastapi import Depends, HTTPException, Response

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

from ._handlers import router  # shared APIRouter
from ._handlers import (
    PasskeyRegistrationStart,
    PasskeyRegistrationFinish,
    PasskeyLoginStart,
    PasskeyLoginFinish,
)

logger = logging.getLogger(__name__)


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
