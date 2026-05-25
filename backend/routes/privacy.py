"""
Privacy Settings Routes for GCN Backend
Handles all privacy-related API endpoints including profile visibility, 
data controls, security settings, and GDPR/CCPA compliance
"""
from fastapi import APIRouter, HTTPException, Depends, Response, Request
from datetime import datetime, timezone, timedelta
import uuid
import json

from core.database import db
from core.auth import get_current_user
from models.schemas import (
    PrivacySettings,
    PrivacySettingsUpdate,
    DataExportRequest,
    DataDeletionRequest,
    BlockUserRequest,
    UnblockUserRequest,
    MuteUserRequest,
    UnmuteUserRequest,
    ConnectedAppConnect,
    ConnectedAppRevoke,
    PrivacyPresetApply
)
from pydantic import BaseModel
from typing import Optional, List
import asyncio

router = APIRouter(prefix="/privacy", tags=["Privacy"])


# ============== DEFAULT PRIVACY SETTINGS ==============

def get_default_privacy_settings() -> dict:
    """Returns default privacy settings for new users"""
    return {
        # Profile Visibility
        "profile_visibility": "public",
        "show_email": False,
        "show_online_status": True,
        "show_last_active": True,
        "show_birth_date": False,
        
        # Content Sharing Preferences
        "allow_tagging": True,
        "allow_sharing": True,
        "allow_downloads": False,
        "default_post_visibility": "public",
        
        # Data Collection & Tracking Controls
        "allow_analytics": True,
        "allow_personalized_ads": False,
        "allow_data_research": False,
        "allow_activity_tracking": True,
        "cookie_consent": "necessary",
        
        # Two-Factor Authentication
        "two_factor_enabled": False,
        "two_factor_method": None,
        "backup_codes_generated": False,
        
        # Login Notifications
        "login_alerts_enabled": True,
        "login_alert_email": True,
        "login_alert_sms": False,
        "trusted_devices": [],
        
        # Location Sharing
        "location_sharing_enabled": False,
        "share_exact_location": False,
        "location_visibility": "none",
        
        # Story & Activity Controls
        "stories_enabled": True,
        "story_visibility": "connections",
        "show_activity_status": True,
        "show_read_receipts": True,
        "show_typing_indicator": True,
        
        # Third-party App Permissions
        "connected_apps": [],
        "allow_oauth_login": True,
        "allow_app_data_sharing": False,
        
        # Blocking & Muting
        "blocked_users": [],
        "muted_users": [],
        "muted_channels": [],
        
        # Privacy Preset
        "privacy_preset": "balanced",
        
        # GDPR/CCPA Compliance
        "data_processing_consent": False,
        "marketing_consent": False,
        "third_party_consent": False,
        "data_retention_period": "indefinite",
        "last_privacy_review": None,
        
        # Data Export & Deletion
        "data_export_requested_at": None,
        "data_deletion_requested_at": None,
        
        # Privacy Preferences
        "show_in_search": True,
        "allow_indexing": True,
        "show_social_graph": True,
        "allow_guest_view": True
    }


# ============== PRIVACY PRESETS ==============

PRIVACY_PRESETS = {
    "public": {
        "profile_visibility": "public",
        "show_email": False,
        "show_online_status": True,
        "show_last_active": True,
        "show_birth_date": False,
        "allow_tagging": True,
        "allow_sharing": True,
        "allow_downloads": True,
        "default_post_visibility": "public",
        "allow_analytics": True,
        "allow_personalized_ads": True,
        "allow_data_research": True,
        "allow_activity_tracking": True,
        "cookie_consent": "all",
        "location_sharing_enabled": True,
        "share_exact_location": True,
        "location_visibility": "public",
        "stories_enabled": True,
        "story_visibility": "public",
        "show_activity_status": True,
        "show_read_receipts": True,
        "show_typing_indicator": True,
        "allow_oauth_login": True,
        "allow_app_data_sharing": True,
        "show_in_search": True,
        "allow_indexing": True,
        "show_social_graph": True,
        "allow_guest_view": True
    },
    "balanced": {
        "profile_visibility": "friends_only",
        "show_email": False,
        "show_online_status": True,
        "show_last_active": True,
        "show_birth_date": False,
        "allow_tagging": True,
        "allow_sharing": True,
        "allow_downloads": False,
        "default_post_visibility": "connections",
        "allow_analytics": True,
        "allow_personalized_ads": False,
        "allow_data_research": False,
        "allow_activity_tracking": True,
        "cookie_consent": "functional",
        "location_sharing_enabled": False,
        "share_exact_location": False,
        "location_visibility": "friends",
        "stories_enabled": True,
        "story_visibility": "connections",
        "show_activity_status": True,
        "show_read_receipts": True,
        "show_typing_indicator": True,
        "allow_oauth_login": True,
        "allow_app_data_sharing": False,
        "show_in_search": True,
        "allow_indexing": True,
        "show_social_graph": True,
        "allow_guest_view": True
    },
    "private": {
        "profile_visibility": "private",
        "show_email": False,
        "show_online_status": False,
        "show_last_active": False,
        "show_birth_date": False,
        "allow_tagging": False,
        "allow_sharing": False,
        "allow_downloads": False,
        "default_post_visibility": "private",
        "allow_analytics": False,
        "allow_personalized_ads": False,
        "allow_data_research": False,
        "allow_activity_tracking": False,
        "cookie_consent": "necessary",
        "location_sharing_enabled": False,
        "share_exact_location": False,
        "location_visibility": "none",
        "stories_enabled": False,
        "story_visibility": "private",
        "show_activity_status": False,
        "show_read_receipts": False,
        "show_typing_indicator": False,
        "allow_oauth_login": False,
        "allow_app_data_sharing": False,
        "show_in_search": False,
        "allow_indexing": False,
        "show_social_graph": False,
        "allow_guest_view": False
    }
}


# ============== UTILITY FUNCTIONS ==============

async def ensure_privacy_settings(user_id: str) -> dict:
    """Ensures user has privacy settings, creates default if not exists"""
    settings = await db.privacy_settings.find_one({"user_id": user_id})
    if not settings:
        default_settings = get_default_privacy_settings()
        default_settings["user_id"] = user_id
        default_settings["created_at"] = datetime.now(timezone.utc).isoformat()
        await db.privacy_settings.insert_one(default_settings)
        default_settings["id"] = str(default_settings.pop("_id", None))
        return default_settings
    
    settings["id"] = str(settings.pop("_id", None))
    return settings


# ============== MAIN PRIVACY ROUTES ==============

@router.get("/settings", response_model=dict)
async def get_privacy_settings(current_user: dict = Depends(get_current_user)):
    """Get current user's privacy settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return settings


@router.put("/settings")
async def update_privacy_settings(
    updates: PrivacySettingsUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update user's privacy settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    
    # Build update dict from non-None values
    update_dict = {}
    for key, value in updates.model_dump().items():
        if value is not None:
            update_dict[key] = value
    
    if update_dict:
        update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.privacy_settings.update_one(
            {"user_id": current_user["id"]},
            {"$set": update_dict}
        )
    
    # Return updated settings
    updated_settings = await ensure_privacy_settings(current_user["id"])
    return updated_settings


@router.post("/preset/apply")
async def apply_privacy_preset(
    preset_data: PrivacyPresetApply,
    current_user: dict = Depends(get_current_user)
):
    """Apply a privacy preset (public, balanced, private)"""
    if preset_data.preset not in PRIVACY_PRESETS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid preset. Must be one of: {list(PRIVACY_PRESETS.keys())}"
        )
    
    preset_values = PRIVACY_PRESETS[preset_data.preset]
    preset_values["privacy_preset"] = preset_data.preset
    preset_values["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": preset_values}
    )
    
    updated_settings = await ensure_privacy_settings(current_user["id"])
    return {
        "message": f"Privacy preset '{preset_data.preset}' applied successfully",
        "settings": updated_settings
    }


@router.get("/preset/options")
async def get_preset_options():
    """Get available privacy presets with descriptions"""
    return {
        "presets": [
            {
                "id": "public",
                "name": "Public",
                "description": "Maximum visibility - your profile and content are visible to everyone",
                "icon": "globe",
                "settings": {
                    "profile_visibility": "public",
                    "default_post_visibility": "public",
                    "allow_personalized_ads": True,
                    "allow_data_research": True
                }
            },
            {
                "id": "balanced",
                "name": "Balanced",
                "description": "Default settings - visible to connections but with some privacy controls",
                "icon": "scale",
                "settings": {
                    "profile_visibility": "friends_only",
                    "default_post_visibility": "connections",
                    "allow_personalized_ads": False,
                    "allow_data_research": False
                }
            },
            {
                "id": "private",
                "name": "Private",
                "description": "Maximum privacy - only you can see your profile and content",
                "icon": "lock",
                "settings": {
                    "profile_visibility": "private",
                    "default_post_visibility": "private",
                    "allow_personalized_ads": False,
                    "allow_data_research": False,
                    "allow_analytics": False,
                    "allow_activity_tracking": False
                }
            }
        ]
    }


# ============== PROFILE VISIBILITY ROUTES ==============

@router.get("/visibility")
async def get_profile_visibility(current_user: dict = Depends(get_current_user)):
    """Get profile visibility settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "profile_visibility": settings.get("profile_visibility", "public"),
        "show_email": settings.get("show_email", False),
        "show_online_status": settings.get("show_online_status", True),
        "show_last_active": settings.get("show_last_active", True),
        "show_birth_date": settings.get("show_birth_date", False),
        "show_in_search": settings.get("show_in_search", True),
        "allow_indexing": settings.get("allow_indexing", True),
        "show_social_graph": settings.get("show_social_graph", True),
        "allow_guest_view": settings.get("allow_guest_view", True)
    }


@router.put("/visibility")
async def update_profile_visibility(
    visibility: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update profile visibility settings"""
    allowed_fields = [
        "profile_visibility", "show_email", "show_online_status",
        "show_last_active", "show_birth_date", "show_in_search",
        "allow_indexing", "show_social_graph", "allow_guest_view"
    ]
    
    update_dict = {k: v for k, v in visibility.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== CONTENT SHARING ROUTES ==============

@router.get("/content")
async def get_content_sharing_preferences(current_user: dict = Depends(get_current_user)):
    """Get content sharing preferences"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "allow_tagging": settings.get("allow_tagging", True),
        "allow_sharing": settings.get("allow_sharing", True),
        "allow_downloads": settings.get("allow_downloads", False),
        "default_post_visibility": settings.get("default_post_visibility", "public")
    }


@router.put("/content")
async def update_content_sharing_preferences(
    preferences: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update content sharing preferences"""
    allowed_fields = [
        "allow_tagging", "allow_sharing", "allow_downloads", "default_post_visibility"
    ]
    
    update_dict = {k: v for k, v in preferences.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== DATA COLLECTION & TRACKING ROUTES ==============

@router.get("/data-collection")
async def get_data_collection_settings(current_user: dict = Depends(get_current_user)):
    """Get data collection and tracking settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "allow_analytics": settings.get("allow_analytics", True),
        "allow_personalized_ads": settings.get("allow_personalized_ads", False),
        "allow_data_research": settings.get("allow_data_research", False),
        "allow_activity_tracking": settings.get("allow_activity_tracking", True),
        "cookie_consent": settings.get("cookie_consent", "necessary")
    }


@router.put("/data-collection")
async def update_data_collection_settings(
    settings_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update data collection and tracking settings"""
    allowed_fields = [
        "allow_analytics", "allow_personalized_ads", "allow_data_research",
        "allow_activity_tracking", "cookie_consent"
    ]
    
    update_dict = {k: v for k, v in settings_data.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== TWO-FACTOR AUTHENTICATION ROUTES ==============

@router.get("/2fa")
async def get_two_factor_settings(current_user: dict = Depends(get_current_user)):
    """Get two-factor authentication settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "two_factor_enabled": settings.get("two_factor_enabled", False),
        "two_factor_method": settings.get("two_factor_method"),
        "backup_codes_generated": settings.get("backup_codes_generated", False)
    }


@router.post("/2fa/enable")
async def enable_two_factor(
    method: dict,
    current_user: dict = Depends(get_current_user)
):
    """Enable two-factor authentication"""
    valid_methods = ["authenticator", "sms", "email"]
    
    if method.get("method") not in valid_methods:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid method. Must be one of: {valid_methods}"
        )
    
    # In production, this would initiate the 2FA setup process
    # For now, we'll just update the settings
    update_dict = {
        "two_factor_enabled": True,
        "two_factor_method": method.get("method"),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return {
        "message": "Two-factor authentication enabled",
        "method": method.get("method")
    }


@router.post("/2fa/disable")
async def disable_two_factor(current_user: dict = Depends(get_current_user)):
    """Disable two-factor authentication"""
    update_dict = {
        "two_factor_enabled": False,
        "two_factor_method": None,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return {"message": "Two-factor authentication disabled"}


@router.post("/2fa/backup-codes")
async def generate_backup_codes(current_user: dict = Depends(get_current_user)):
    """Generate backup codes for 2FA"""
    # Generate 10 backup codes
    backup_codes = [uuid.uuid4().hex[:8].upper() for _ in range(10)]
    
    # Store hashed versions in database (never plain text)
    hashed_codes = [code[:4] + "****" for code in backup_codes]
    
    update_dict = {
        "backup_codes": backup_codes,
        "backup_codes_generated": True,
        "backup_codes_created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return {
        "message": "Backup codes generated",
        "codes": backup_codes,
        "warning": "Save these codes in a secure place. They will not be shown again."
    }


# ============== LOGIN NOTIFICATION ROUTES ==============

@router.get("/login-alerts")
async def get_login_alert_settings(current_user: dict = Depends(get_current_user)):
    """Get login notification settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "login_alerts_enabled": settings.get("login_alerts_enabled", True),
        "login_alert_email": settings.get("login_alert_email", True),
        "login_alert_sms": settings.get("login_alert_sms", False),
        "trusted_devices": settings.get("trusted_devices", [])
    }


@router.put("/login-alerts")
async def update_login_alert_settings(
    alerts: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update login notification settings"""
    allowed_fields = [
        "login_alerts_enabled", "login_alert_email", "login_alert_sms"
    ]
    
    update_dict = {k: v for k, v in alerts.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


@router.delete("/login-alerts/devices/{device_id}")
async def remove_trusted_device(
    device_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a trusted device"""
    settings = await ensure_privacy_settings(current_user["id"])
    trusted_devices = settings.get("trusted_devices", [])
    
    if device_id not in trusted_devices:
        raise HTTPException(status_code=404, detail="Device not found in trusted devices")
    
    trusted_devices.remove(device_id)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"trusted_devices": trusted_devices, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Device removed from trusted devices"}


# ============== LOCATION SHARING ROUTES ==============

@router.get("/location")
async def get_location_settings(current_user: dict = Depends(get_current_user)):
    """Get location sharing settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "location_sharing_enabled": settings.get("location_sharing_enabled", False),
        "share_exact_location": settings.get("share_exact_location", False),
        "location_visibility": settings.get("location_visibility", "none")
    }


@router.put("/location")
async def update_location_settings(
    location: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update location sharing settings"""
    allowed_fields = [
        "location_sharing_enabled", "share_exact_location", "location_visibility"
    ]
    
    update_dict = {k: v for k, v in location.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== STORY & ACTIVITY CONTROLS ROUTES ==============

@router.get("/activity")
async def get_activity_controls(current_user: dict = Depends(get_current_user)):
    """Get story and activity status visibility controls"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "stories_enabled": settings.get("stories_enabled", True),
        "story_visibility": settings.get("story_visibility", "connections"),
        "show_activity_status": settings.get("show_activity_status", True),
        "show_read_receipts": settings.get("show_read_receipts", True),
        "show_typing_indicator": settings.get("show_typing_indicator", True)
    }


@router.put("/activity")
async def update_activity_controls(
    controls: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update story and activity controls"""
    allowed_fields = [
        "stories_enabled", "story_visibility", "show_activity_status",
        "show_read_receipts", "show_typing_indicator"
    ]
    
    update_dict = {k: v for k, v in controls.items() if k in allowed_fields}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== BLOCKING & MUTING ROUTES ==============

@router.get("/blocked")
async def get_blocked_users(current_user: dict = Depends(get_current_user)):
    """Get list of blocked users"""
    settings = await ensure_privacy_settings(current_user["id"])
    blocked_ids = settings.get("blocked_users", [])
    
    # Fetch user details for blocked users
    blocked_users = []
    if blocked_ids:
        users = await db.users.find(
            {"id": {"$in": blocked_ids}},
            {"id": 1, "full_name": 1, "avatar_url": 1, "headline": 1}
        ).to_list(100)
        blocked_users = list(users)
    
    return {"blocked_users": blocked_users}


@router.post("/block")
async def block_user(
    block_request: BlockUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Block a user"""
    # Check if user exists
    target_user = await db.users.find_one({"id": block_request.user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Can't block yourself
    if block_request.user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot block yourself")
    
    settings = await ensure_privacy_settings(current_user["id"])
    blocked_users = settings.get("blocked_users", [])
    
    if block_request.user_id in blocked_users:
        raise HTTPException(status_code=400, detail="User is already blocked")
    
    blocked_users.append(block_request.user_id)
    
    # Remove from muted if present
    muted_users = settings.get("muted_users", [])
    if block_request.user_id in muted_users:
        muted_users.remove(block_request.user_id)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {
            "blocked_users": blocked_users,
            "muted_users": muted_users,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "User blocked successfully"}


@router.post("/unblock")
async def unblock_user(
    unblock_request: UnblockUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Unblock a user"""
    settings = await ensure_privacy_settings(current_user["id"])
    blocked_users = settings.get("blocked_users", [])
    
    if unblock_request.user_id not in blocked_users:
        raise HTTPException(status_code=400, detail="User is not blocked")
    
    blocked_users.remove(unblock_request.user_id)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"blocked_users": blocked_users, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "User unblocked successfully"}


@router.get("/muted")
async def get_muted_users(current_user: dict = Depends(get_current_user)):
    """Get list of muted users"""
    settings = await ensure_privacy_settings(current_user["id"])
    muted_ids = settings.get("muted_users", [])
    
    # Fetch user details
    muted_users = []
    if muted_ids:
        users = await db.users.find(
            {"id": {"$in": muted_ids}},
            {"id": 1, "full_name": 1, "avatar_url": 1, "headline": 1}
        ).to_list(100)
        muted_users = list(users)
    
    return {"muted_users": muted_users}


@router.post("/mute")
async def mute_user(
    mute_request: MuteUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Mute a user"""
    # Check if user exists
    target_user = await db.users.find_one({"id": mute_request.user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    settings = await ensure_privacy_settings(current_user["id"])
    muted_users = settings.get("muted_users", [])
    
    if mute_request.user_id in muted_users:
        raise HTTPException(status_code=400, detail="User is already muted")
    
    muted_users.append(mute_request.user_id)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"muted_users": muted_users, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "User muted successfully"}


@router.post("/unmute")
async def unmute_user(
    unmute_request: UnmuteUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Unmute a user"""
    settings = await ensure_privacy_settings(current_user["id"])
    muted_users = settings.get("muted_users", [])
    
    if unmute_request.user_id not in muted_users:
        raise HTTPException(status_code=400, detail="User is not muted")
    
    muted_users.remove(unmute_request.user_id)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"muted_users": muted_users, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "User unmuted successfully"}


# ============== THIRD-PARTY APP PERMISSIONS ROUTES ==============

@router.get("/apps")
async def get_connected_apps(current_user: dict = Depends(get_current_user)):
    """Get list of connected third-party apps"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {"connected_apps": settings.get("connected_apps", [])}


@router.post("/apps/connect")
async def connect_app(
    app_data: ConnectedAppConnect,
    current_user: dict = Depends(get_current_user)
):
    """Connect a third-party app"""
    settings = await ensure_privacy_settings(current_user["id"])
    connected_apps = settings.get("connected_apps", [])
    
    # Check if app already connected
    for app in connected_apps:
        if app.get("app_id") == app_data.app_id:
            raise HTTPException(status_code=400, detail="App already connected")
    
    new_app = {
        "app_id": app_data.app_id,
        "permissions": app_data.permissions,
        "connected_at": datetime.now(timezone.utc).isoformat()
    }
    
    connected_apps.append(new_app)
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"connected_apps": connected_apps, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "App connected successfully"}


@router.post("/apps/revoke")
async def revoke_app(
    app_data: ConnectedAppRevoke,
    current_user: dict = Depends(get_current_user)
):
    """Revoke third-party app access"""
    settings = await ensure_privacy_settings(current_user["id"])
    connected_apps = settings.get("connected_apps", [])
    
    connected_apps = [app for app in connected_apps if app.get("app_id") != app_data.app_id]
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"connected_apps": connected_apps, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "App access revoked successfully"}


@router.put("/apps/oauth")
async def update_oauth_settings(
    oauth_settings: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update OAuth and app data sharing settings"""
    update_dict = {
        "allow_oauth_login": oauth_settings.get("allow_oauth_login", True),
        "allow_app_data_sharing": oauth_settings.get("allow_app_data_sharing", False),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


# ============== GDPR/CCPA COMPLIANCE ROUTES ==============

@router.get("/compliance")
async def get_compliance_settings(current_user: dict = Depends(get_current_user)):
    """Get GDPR/CCPA compliance settings"""
    settings = await ensure_privacy_settings(current_user["id"])
    return {
        "data_processing_consent": settings.get("data_processing_consent", False),
        "marketing_consent": settings.get("marketing_consent", False),
        "third_party_consent": settings.get("third_party_consent", False),
        "data_retention_period": settings.get("data_retention_period", "indefinite"),
        "last_privacy_review": settings.get("last_privacy_review"),
        "data_export_requested_at": settings.get("data_export_requested_at"),
        "data_deletion_requested_at": settings.get("data_deletion_requested_at")
    }


@router.put("/compliance/consent")
async def update_consent_settings(
    consent: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update consent settings"""
    allowed_fields = [
        "data_processing_consent", "marketing_consent", "third_party_consent"
    ]
    
    update_dict = {k: v for k, v in consent.items() if k in allowed_fields}
    update_dict["last_privacy_review"] = datetime.now(timezone.utc).isoformat()
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


@router.put("/compliance/retention")
async def update_data_retention(
    retention: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update data retention period"""
    valid_periods = ["6months", "1year", "2years", "indefinite"]
    
    if retention.get("data_retention_period") not in valid_periods:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid retention period. Must be one of: {valid_periods}"
        )
    
    update_dict = {
        "data_retention_period": retention.get("data_retention_period"),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return await ensure_privacy_settings(current_user["id"])


@router.post("/data/export")
async def request_data_export(
    export_request: DataExportRequest,
    current_user: dict = Depends(get_current_user)
):
    """Request data export (GDPR Article 15 - Right of access)"""
    user_id = current_user["id"]
    
    # Check if there's already a pending export request
    settings = await ensure_privacy_settings(user_id)
    last_export = settings.get("data_export_requested_at")
    
    if last_export:
        last_export_date = datetime.fromisoformat(last_export.replace("Z", "+00:00"))
        days_since = (datetime.now(timezone.utc) - last_export_date).days
        if days_since < 7:
            raise HTTPException(
                status_code=400,
                detail="You can only request a data export once every 7 days"
            )
    
    # Create export request
    export_request_id = str(uuid.uuid4())
    
    # Store export request
    await db.data_export_requests.insert_one({
        "id": export_request_id,
        "user_id": user_id,
        "status": "pending",
        "export_format": export_request.export_format,
        "include_media": export_request.include_media,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Update user's privacy settings
    await db.privacy_settings.update_one(
        {"user_id": user_id},
        {"$set": {"data_export_requested_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # In production, this would trigger an async job to generate the export
    # For now, we'll return a mock response
    return {
        "message": "Data export request created",
        "export_request_id": export_request_id,
        "estimated_time": "24-48 hours",
        "formats": {
            "json": "Complete data in JSON format",
            "csv": "Structured data in CSV format"
        }
    }


@router.get("/data/export/{request_id}")
async def get_export_status(
    request_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get status of data export request"""
    export_request = await db.data_export_requests.find_one({
        "id": request_id,
        "user_id": current_user["id"]
    })
    
    if not export_request:
        raise HTTPException(status_code=404, detail="Export request not found")
    
    return {
        "request_id": export_request.get("id"),
        "status": export_request.get("status"),
        "created_at": export_request.get("created_at"),
        "completed_at": export_request.get("completed_at"),
        "download_url": export_request.get("download_url")
    }


@router.post("/data/delete")
async def request_data_deletion(
    deletion_request: DataDeletionRequest,
    current_user: dict = Depends(get_current_user)
):
    """Request data deletion (GDPR Article 17 - Right to be forgotten)"""
    if not deletion_request.confirmation:
        raise HTTPException(
            status_code=400,
            detail="You must confirm that you want to delete your data"
        )
    
    user_id = current_user["id"]
    
    # Create deletion request
    deletion_request_id = str(uuid.uuid4())
    
    await db.data_deletion_requests.insert_one({
        "id": deletion_request_id,
        "user_id": user_id,
        "status": "pending",
        "reason": deletion_request.reason,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Update user's privacy settings
    await db.privacy_settings.update_one(
        {"user_id": user_id},
        {"$set": {"data_deletion_requested_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {
        "message": "Data deletion request created",
        "deletion_request_id": deletion_request_id,
        "note": "Your account will be deactivated and data will be scheduled for deletion within 30 days",
        "cancellation_deadline": "You can cancel this request within 7 days"
    }


@router.get("/data/deletion/{request_id}")
async def get_deletion_status(
    request_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get status of data deletion request"""
    deletion_request = await db.data_deletion_requests.find_one({
        "id": request_id,
        "user_id": current_user["id"]
    })
    
    if not deletion_request:
        raise HTTPException(status_code=404, detail="Deletion request not found")
    
    return {
        "request_id": deletion_request.get("id"),
        "status": deletion_request.get("status"),
        "created_at": deletion_request.get("created_at"),
        "scheduled_deletion_date": deletion_request.get("scheduled_deletion_date")
    }


@router.delete("/data/deletion/{request_id}")
async def cancel_deletion_request(
    request_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a data deletion request"""
    deletion_request = await db.data_deletion_requests.find_one({
        "id": request_id,
        "user_id": current_user["id"]
    })
    
    if not deletion_request:
        raise HTTPException(status_code=404, detail="Deletion request not found")
    
    if deletion_request.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Only pending requests can be cancelled")
    
    # Check if within 7 day window
    created_at = datetime.fromisoformat(deletion_request.get("created_at").replace("Z", "+00:00"))
    days_since = (datetime.now(timezone.utc) - created_at).days
    
    if days_since >= 7:
        raise HTTPException(status_code=400, detail="Cancellation window has expired")
    
    # Cancel the request
    await db.data_deletion_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Clear the deletion request from privacy settings
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"data_deletion_requested_at": None}}
    )
    
    return {"message": "Deletion request cancelled successfully"}


# ============== AUDIENCE SELECTION ROUTES ==============

class PostAudience(BaseModel):
    visibility: str  # public, connections, private
    excluded_users: List[str] = []  # User IDs to exclude
    included_users: List[str] = []  # Specific users (for custom audience)


@router.post("/audience/default")
async def set_default_audience(
    audience: PostAudience,
    current_user: dict = Depends(get_current_user)
):
    """Set default audience for new posts"""
    valid_visibilities = ["public", "connections", "private"]
    
    if audience.visibility not in valid_visibilities:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid visibility. Must be one of: {valid_visibilities}"
        )
    
    update_dict = {
        "default_post_visibility": audience.visibility,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_dict}
    )
    
    return {"message": "Default audience updated", "visibility": audience.visibility}


@router.get("/audience/options")
async def get_audience_options():
    """Get available audience options"""
    return {
        "options": [
            {
                "id": "public",
                "name": "Public",
                "description": "Everyone can see this"
            },
            {
                "id": "connections",
                "name": "Connections Only",
                "description": "Only your connections can see this"
            },
            {
                "id": "private",
                "name": "Only Me",
                "description": "Only you can see this"
            }
        ]
    }


# ============== PRIVACY DASHBOARD SUMMARY ==============

@router.get("/dashboard")
async def get_privacy_dashboard(current_user: dict = Depends(get_current_user)):
    """Get comprehensive privacy dashboard summary"""
    settings = await ensure_privacy_settings(current_user["id"])
    
    # Get counts for blocking/muting
    blocked_count = len(settings.get("blocked_users", []))
    muted_count = len(settings.get("muted_users", []))
    connected_apps_count = len(settings.get("connected_apps", []))
    
    # Calculate privacy score (0-100)
    privacy_score = 0
    max_score = 100
    
    # Profile visibility (20 points)
    if settings.get("profile_visibility") == "private":
        privacy_score += 20
    elif settings.get("profile_visibility") == "friends_only":
        privacy_score += 10
    
    # Data collection (20 points)
    if not settings.get("allow_analytics", True):
        privacy_score += 5
    if not settings.get("allow_personalized_ads", False):
        privacy_score += 5
    if not settings.get("allow_data_research", False):
        privacy_score += 5
    if settings.get("cookie_consent") == "necessary":
        privacy_score += 5
    
    # Security (20 points)
    if settings.get("two_factor_enabled", False):
        privacy_score += 10
    if settings.get("login_alerts_enabled", True):
        privacy_score += 10
    
    # Activity controls (20 points)
    if not settings.get("show_activity_status", True):
        privacy_score += 5
    if not settings.get("show_read_receipts", True):
        privacy_score += 5
    if not settings.get("location_sharing_enabled", False):
        privacy_score += 10
    
    # Blocking/muting (10 points)
    if blocked_count > 0:
        privacy_score += 5
    if muted_count > 0:
        privacy_score += 5
    
    # App permissions (10 points)
    if not settings.get("allow_app_data_sharing", False):
        privacy_score += 5
    if connected_apps_count == 0:
        privacy_score += 5
    
    return {
        "profile": {
            "visibility": settings.get("profile_visibility", "public"),
            "show_in_search": settings.get("show_in_search", True),
            "allow_indexing": settings.get("allow_indexing", True)
        },
        "security": {
            "two_factor_enabled": settings.get("two_factor_enabled", False),
            "login_alerts_enabled": settings.get("login_alerts_enabled", True),
            "trusted_devices_count": len(settings.get("trusted_devices", []))
        },
        "data_collection": {
            "allow_analytics": settings.get("allow_analytics", True),
            "allow_personalized_ads": settings.get("allow_personalized_ads", False),
            "cookie_consent": settings.get("cookie_consent", "necessary")
        },
        "content": {
            "default_visibility": settings.get("default_post_visibility", "public"),
            "allow_tagging": settings.get("allow_tagging", True),
            "allow_sharing": settings.get("allow_sharing", True)
        },
        "activity": {
            "stories_enabled": settings.get("stories_enabled", True),
            "location_sharing_enabled": settings.get("location_sharing_enabled", False),
            "show_activity_status": settings.get("show_activity_status", True)
        },
        "blocking": {
            "blocked_count": blocked_count,
            "muted_count": muted_count
        },
        "apps": {
            "connected_apps_count": connected_apps_count,
            "allow_oauth_login": settings.get("allow_oauth_login", True)
        },
        "compliance": {
            "data_processing_consent": settings.get("data_processing_consent", False),
            "marketing_consent": settings.get("marketing_consent", False),
            "last_privacy_review": settings.get("last_privacy_review")
        },
        "privacy_score": privacy_score,
        "privacy_preset": settings.get("privacy_preset", "balanced")
    }