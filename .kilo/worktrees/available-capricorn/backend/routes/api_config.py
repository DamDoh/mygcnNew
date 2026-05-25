"""
API Configuration Routes for GCN Backend
Allows admins to manage third-party API keys through the dashboard
"""
import os
import base64
import hashlib
from datetime import datetime, timezone
from typing import Optional
from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from core.database import db
from core.auth import get_current_user

router = APIRouter(prefix="/admin/config", tags=["Admin Config"])


# Encryption key - derived from JWT_SECRET for consistency
def get_encryption_key():
    """Derive encryption key from JWT_SECRET"""
    jwt_secret = os.environ.get("JWT_SECRET")
    if not jwt_secret:
        raise ValueError("JWT_SECRET environment variable is required")
    # Create a 32-byte key from the secret
    key = hashlib.sha256(jwt_secret.encode()).digest()
    return base64.urlsafe_b64encode(key)


def encrypt_value(value: str) -> str:
    """Encrypt a sensitive value"""
    if not value:
        return ""
    fernet = Fernet(get_encryption_key())
    return fernet.encrypt(value.encode()).decode()


def decrypt_value(encrypted_value: str) -> str:
    """Decrypt a sensitive value"""
    if not encrypted_value:
        return ""
    try:
        fernet = Fernet(get_encryption_key())
        return fernet.decrypt(encrypted_value.encode()).decode()
    except Exception:
        return ""


# Pydantic models
class APIKeyConfig(BaseModel):
    service: str
    api_key: str
    additional_config: Optional[dict] = None


class APIKeyUpdate(BaseModel):
    api_key: Optional[str] = None
    additional_config: Optional[dict] = None
    enabled: Optional[bool] = None


# Service definitions
SUPPORTED_SERVICES = {
    "stripe": {
        "name": "Stripe",
        "description": "Payment processing for GCN Pay",
        "key_prefix": "sk_",
        "docs_url": "https://dashboard.stripe.com/apikeys",
        "required_env": "STRIPE_API_KEY",
        "icon": "credit-card"
    },
    "resend": {
        "name": "Resend",
        "description": "Email notifications and digests",
        "key_prefix": "re_",
        "docs_url": "https://resend.com/api-keys",
        "required_env": "RESEND_API_KEY",
        "additional_fields": ["sender_email"],
        "icon": "envelope"
    },
    "emergent_llm": {
        "name": "Emergent LLM",
        "description": "AI features powered by GPT-5.2",
        "key_prefix": "sk-emergent",
        "docs_url": "https://emergentagent.com/profile",
        "required_env": "EMERGENT_LLM_KEY",
        "icon": "brain"
    },
    "openai": {
        "name": "OpenAI",
        "description": "Alternative AI provider (GPT models)",
        "key_prefix": "sk-",
        "docs_url": "https://platform.openai.com/api-keys",
        "required_env": "OPENAI_API_KEY",
        "icon": "sparkle"
    }
}


# Helper function to verify admin access
async def verify_admin(user: dict):
    """Check if user has admin privileges"""
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    if user.get("trust_score", 0) >= 500:
        return True
    return False


def mask_api_key(key: str) -> str:
    """Mask API key for display (show first 8 and last 4 characters)"""
    if not key or len(key) < 16:
        return "••••••••••••"
    return f"{key[:8]}••••••••{key[-4:]}"


@router.get("/services")
async def get_supported_services(user: dict = Depends(get_current_user)):
    """Get list of supported third-party services"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return {"services": SUPPORTED_SERVICES}


@router.get("/status")
async def get_api_config_status(user: dict = Depends(get_current_user)):
    """Get configuration status for all services"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    status = {}
    
    for service_id, service_info in SUPPORTED_SERVICES.items():
        # Check database first
        db_config = await db.api_configs.find_one(
            {"service": service_id},
            {"_id": 0}
        )
        
        # Check environment variable as fallback
        env_key = os.environ.get(service_info["required_env"], "")
        
        if db_config and db_config.get("api_key_encrypted"):
            decrypted_key = decrypt_value(db_config["api_key_encrypted"])
            status[service_id] = {
                "configured": True,
                "source": "database",
                "enabled": db_config.get("enabled", True),
                "masked_key": mask_api_key(decrypted_key),
                "last_updated": db_config.get("updated_at"),
                "updated_by": db_config.get("updated_by"),
                "additional_config": db_config.get("additional_config", {})
            }
        elif env_key:
            status[service_id] = {
                "configured": True,
                "source": "environment",
                "enabled": True,
                "masked_key": mask_api_key(env_key),
                "last_updated": None,
                "updated_by": None,
                "additional_config": {}
            }
        else:
            status[service_id] = {
                "configured": False,
                "source": None,
                "enabled": False,
                "masked_key": None,
                "last_updated": None,
                "updated_by": None,
                "additional_config": {}
            }
        
        # Add service metadata
        status[service_id]["name"] = service_info["name"]
        status[service_id]["description"] = service_info["description"]
        status[service_id]["docs_url"] = service_info["docs_url"]
        status[service_id]["icon"] = service_info.get("icon", "key")
        status[service_id]["additional_fields"] = service_info.get("additional_fields", [])
    
    return {"configs": status}


@router.put("/{service_id}")
async def update_api_config(
    service_id: str,
    config: APIKeyUpdate,
    user: dict = Depends(get_current_user)
):
    """Update API configuration for a service"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if service_id not in SUPPORTED_SERVICES:
        raise HTTPException(status_code=400, detail=f"Unsupported service: {service_id}")
    
    service_info = SUPPORTED_SERVICES[service_id]
    
    # Validate API key prefix if provided
    if config.api_key:
        expected_prefix = service_info.get("key_prefix", "")
        if expected_prefix and not config.api_key.startswith(expected_prefix):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid API key format. Expected prefix: {expected_prefix}"
            )
    
    # Build update document
    update_doc = {
        "service": service_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": user["id"]
    }
    
    if config.api_key is not None:
        update_doc["api_key_encrypted"] = encrypt_value(config.api_key)
    
    if config.additional_config is not None:
        update_doc["additional_config"] = config.additional_config
    
    if config.enabled is not None:
        update_doc["enabled"] = config.enabled
    
    # Upsert the configuration
    result = await db.api_configs.update_one(
        {"service": service_id},
        {"$set": update_doc},
        upsert=True
    )
    
    return {
        "message": f"{service_info['name']} configuration updated",
        "service": service_id,
        "updated": result.modified_count > 0 or result.upserted_id is not None
    }


@router.delete("/{service_id}")
async def delete_api_config(
    service_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete API configuration for a service (falls back to env vars)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if service_id not in SUPPORTED_SERVICES:
        raise HTTPException(status_code=400, detail=f"Unsupported service: {service_id}")
    
    result = await db.api_configs.delete_one({"service": service_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    return {
        "message": "Configuration deleted. Will fall back to environment variable.",
        "service": service_id
    }


@router.post("/{service_id}/test")
async def test_api_connection(
    service_id: str,
    user: dict = Depends(get_current_user)
):
    """Test API connection for a service"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if service_id not in SUPPORTED_SERVICES:
        raise HTTPException(status_code=400, detail=f"Unsupported service: {service_id}")
    
    # Get the API key
    api_key = await get_api_key(service_id)
    
    if not api_key:
        return {
            "success": False,
            "service": service_id,
            "error": "No API key configured"
        }
    
    # Test each service
    try:
        if service_id == "stripe":
            import stripe
            stripe.api_key = api_key
            # Simple balance check
            stripe.Balance.retrieve()
            return {"success": True, "service": service_id, "message": "Stripe connection successful"}
        
        elif service_id == "resend":
            import resend
            resend.api_key = api_key
            # Test API key by listing domains (lightweight call)
            resend.Domains.list()
            return {"success": True, "service": service_id, "message": "Resend connection successful"}
        
        elif service_id == "emergent_llm" or service_id == "openai":
            # For LLM services, just validate the key format
            if api_key and len(api_key) > 10:
                return {"success": True, "service": service_id, "message": "API key format valid"}
            return {"success": False, "service": service_id, "error": "Invalid API key format"}
        
        else:
            return {"success": True, "service": service_id, "message": "Configuration saved"}
    
    except Exception as e:
        return {
            "success": False,
            "service": service_id,
            "error": str(e)
        }


# Utility function to get API key (used by other services)
async def get_api_key(service_id: str) -> Optional[str]:
    """
    Get API key for a service.
    Priority: Database > Environment Variable
    """
    if service_id not in SUPPORTED_SERVICES:
        return None
    
    # Check database first
    db_config = await db.api_configs.find_one({"service": service_id})
    
    if db_config and db_config.get("enabled", True) and db_config.get("api_key_encrypted"):
        decrypted = decrypt_value(db_config["api_key_encrypted"])
        if decrypted:
            return decrypted
    
    # Fall back to environment variable
    env_var = SUPPORTED_SERVICES[service_id]["required_env"]
    return os.environ.get(env_var, "")


async def get_additional_config(service_id: str) -> dict:
    """Get additional configuration for a service"""
    db_config = await db.api_configs.find_one({"service": service_id})
    return db_config.get("additional_config", {}) if db_config else {}
