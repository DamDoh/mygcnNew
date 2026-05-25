"""
Enhanced Notification Preferences Routes for GCN
Granular control over push notifications with timezone, quiet hours, and digest settings
"""

from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import logging

from core.database import db
from core.auth import get_current_user

router = APIRouter(prefix="/notifications/preferences", tags=["Notification Preferences"])

logger = logging.getLogger(__name__)


# ============== ENHANCED PREFERENCES SCHEMA ==============

class PushPreferences(BaseModel):
    """Per-category push notification settings"""
    messages_push: bool = True
    reactions_push: bool = True
    connection_requests_push: bool = True
    post_reactions_push: bool = True
    post_comments_push: bool = True
    solution_votes_push: bool = True
    event_rsvps_push: bool = True
    event_reminders_push: bool = True
    event_updates_push: bool = True
    cohosts_push: bool = True
    mentions_push: bool = True
    replies_push: bool = True
    tier_updates_push: bool = True
    digest_push: bool = True


class QuietHoursSettings(BaseModel):
    """Quiet hours configuration"""
    quiet_hours_enabled: bool = False
    quiet_hours_start: int = 22  # 0-23
    quiet_hours_end: int = 7     # 0-23


class DigestSettings(BaseModel):
    """Digest notification settings"""
    digest_enabled: bool = False
    digest_frequency: str = "daily"  # "daily", "weekly", "monthly"
    digest_time: str = "09:00"  # Local time in user's timezone
    digest_include_categories: List[str] = [
        "messages", "reactions", "connections", "events", "solutions"
    ]


class ActivityBasedSettings(BaseModel):
    """Activity-based delivery settings"""
    send_when_active: bool = True  # Only send when user is active
    activity_threshold_minutes: int = 30  # Consider active if seen within this many minutes
    respect_timezone: bool = True  # Convert times to user's timezone


class PlatformSpecificSettings(BaseModel):
    """Platform-specific push options"""
    apns_critical_alert: bool = False  # iOS critical alerts (bypass silent mode)
    apns_mutable_content: bool = True  # Allow notification service to modify
    fcm_priority: str = "high"  # "high" or "normal"
    android_channel_id: Optional[str] = None  # Android notification channel


class EnhancedNotificationPreferences(BaseModel):
    """Complete enhanced notification preferences"""
    # Master toggles
    push_enabled: bool = True
    email_enabled: bool = True
    in_app_enabled: bool = True
    
    # Per-category push settings
    push_preferences: PushPreferences = Field(default_factory=PushPreferences)
    
    # Per-category email settings
    email_connection_requests: bool = True
    email_post_reactions: bool = True
    email_post_comments: bool = True
    email_solution_votes: bool = True
    email_event_rsvps: bool = True
    email_tier_updates: bool = True
    email_weekly_digest: bool = True
    
    # Per-category in-app settings
    in_app_connection_requests: bool = True
    in_app_post_reactions: bool = True
    in_app_post_comments: bool = True
    in_app_solution_votes: bool = True
    in_app_event_rsvps: bool = True
    in_app_tier_updates: bool = True
    
    # Quiet hours
    quiet_hours: QuietHoursSettings = Field(default_factory=QuietHoursSettings)
    
    # Digest settings
    digest: DigestSettings = Field(default_factory=DigestSettings)
    
    # Activity-based delivery
    activity_based: ActivityBasedSettings = Field(default_factory=ActivityBasedSettings)
    
    # Platform-specific
    platform: PlatformSpecificSettings = Field(default_factory=PlatformSpecificSettings)
    
    # Timestamps
    updated_at: Optional[str] = None


# ============== ROUTES ==============

@router.get("", response_model=EnhancedNotificationPreferences)
async def get_enhanced_preferences(current_user: dict = Depends(get_current_user)):
    """Get user's enhanced notification preferences"""
    try:
        prefs = await db.notification_preferences.find_one(
            {"user_id": current_user["id"]},
            {"_id": 0}
        )
        
        if not prefs:
            # Return defaults
            return EnhancedNotificationPreferences(
                user_id=current_user["id"],
                updated_at=datetime.now(timezone.utc).isoformat()
            )
        
        # Remove user_id from response (it's in the model but not needed in response)
        prefs.pop("user_id", None)
        
        return EnhancedNotificationPreferences(**prefs)
        
    except Exception as e:
        logger.error(f"Error getting preferences for user {current_user['id']}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get preferences")


@router.put("")
async def update_enhanced_preferences(
    prefs: EnhancedNotificationPreferences,
    current_user: dict = Depends(get_current_user)
):
    """Update user's enhanced notification preferences"""
    try:
        update_data = prefs.dict(exclude_unset=True)
        update_data["user_id"] = current_user["id"]
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        await db.notification_preferences.update_one(
            {"user_id": current_user["id"]},
            {"$set": update_data},
            upsert=True
        )
        
        return {"message": "Preferences updated successfully"}
        
    except Exception as e:
        logger.error(f"Error updating preferences for user {current_user['id']}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update preferences")


@router.get("/summary")
async def get_preferences_summary(current_user: dict = Depends(get_current_user)):
    """Get a summary of notification preferences (for UI display)"""
    try:
        prefs = await db.notification_preferences.find_one(
            {"user_id": current_user["id"]},
            {"_id": 0}
        )
        
        if not prefs:
            prefs = EnhancedNotificationPreferences(
                user_id=current_user["id"]
            ).dict()
        
        # Create summary
        summary = {
            "push": {
                "enabled": prefs.get("push_enabled", True),
                "categories": {
                    "messages": prefs.get("push_preferences", {}).get("messages_push", True),
                    "reactions": prefs.get("push_preferences", {}).get("reactions_push", True),
                    "connections": prefs.get("push_preferences", {}).get("connection_requests_push", True),
                    "events": prefs.get("push_preferences", {}).get("event_rsvps_push", True),
                    "mentions": prefs.get("push_preferences", {}).get("mentions_push", True),
                }
            },
            "email": {
                "enabled": prefs.get("email_enabled", True),
                "categories": {
                    "messages": False,  # Not implemented yet
                    "reactions": prefs.get("email_post_reactions", True),
                    "connections": prefs.get("email_connection_requests", True),
                    "events": prefs.get("email_event_rsvps", True),
                }
            },
            "in_app": {
                "enabled": prefs.get("in_app_enabled", True),
            },
            "quiet_hours": {
                "enabled": prefs.get("quiet_hours", {}).get("quiet_hours_enabled", False),
                "start": prefs.get("quiet_hours", {}).get("quiet_hours_start", 22),
                "end": prefs.get("quiet_hours", {}).get("quiet_hours_end", 7)
            },
            "digest": {
                "enabled": prefs.get("digest", {}).get("digest_enabled", False),
                "frequency": prefs.get("digest", {}).get("digest_frequency", "daily")
            },
            "activity_based": {
                "enabled": prefs.get("activity_based", {}).get("send_when_active", True)
            }
        }
        
        return summary
        
    except Exception as e:
        logger.error(f"Error getting preferences summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to get preferences summary")


@router.get("/defaults")
async def get_preference_defaults():
    """Get default preference values for UI"""
    return {
        "push": {
            "messages_push": True,
            "reactions_push": True,
            "connection_requests_push": True,
            "post_reactions_push": True,
            "post_comments_push": True,
            "solution_votes_push": True,
            "event_rsvps_push": True,
            "event_reminders_push": True,
            "event_updates_push": True,
            "cohosts_push": True,
            "mentions_push": True,
            "replies_push": True,
            "tier_updates_push": True,
            "digest_push": True
        },
        "quiet_hours": {
            "quiet_hours_enabled": False,
            "quiet_hours_start": 22,
            "quiet_hours_end": 7
        },
        "digest": {
            "digest_enabled": False,
            "digest_frequency": "daily",
            "digest_time": "09:00"
        },
        "activity_based": {
            "send_when_active": True,
            "activity_threshold_minutes": 30
        }
    }
