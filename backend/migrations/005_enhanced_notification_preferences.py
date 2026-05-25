"""
Migration: Enhanced Notification Preferences
Adds granular push notification controls, quiet hours, digest settings, and activity-based delivery
"""

import asyncio
import logging
from datetime import datetime, timezone

from core.database import db

logger = logging.getLogger(__name__)

# Default push preferences per category
DEFAULT_PUSH_PREFS = {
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
}

# Default quiet hours
DEFAULT_QUIET_HOURS = {
    "quiet_hours_enabled": False,
    "quiet_hours_start": 22,
    "quiet_hours_end": 7
}

# Default digest settings
DEFAULT_DIGEST = {
    "digest_enabled": False,
    "digest_frequency": "daily",
    "digest_time": "09:00",
    "digest_include_categories": ["messages", "reactions", "connections", "events", "solutions"]
}

# Default activity-based settings
DEFAULT_ACTIVITY_BASED = {
    "send_when_active": True,
    "activity_threshold_minutes": 30,
    "respect_timezone": True
}

# Default platform settings
DEFAULT_PLATFORM = {
    "apns_critical_alert": False,
    "apns_mutable_content": True,
    "fcm_priority": "high",
    "android_channel_id": None
}


async def migrate():
    """Migrate notification preferences to enhanced schema"""
    logger.info("Starting enhanced notification preferences migration...")
    
    # Get all existing notification preferences
    existing_prefs = await db.notification_preferences.find({}).to_list(10000)
    
    updated_count = 0
    for pref in existing_prefs:
        user_id = pref["user_id"]
        changes = {}
        
        # Check if we need to add push_preferences
        if "push_preferences" not in pref:
            changes["push_preferences"] = DEFAULT_PUSH_PREFS
        
        # Check if we need to add quiet_hours
        if "quiet_hours" not in pref:
            changes["quiet_hours"] = DEFAULT_QUIET_HOURS
        
        # Check if we need to add digest settings
        if "digest" not in pref:
            changes["digest"] = DEFAULT_DIGEST
        
        # Check if we need to add activity_based
        if "activity_based" not in pref:
            changes["activity_based"] = DEFAULT_ACTIVITY_BASED
        
        # Check if we need to add platform settings
        if "platform" not in pref:
            changes["platform"] = DEFAULT_PLATFORM
        
        # Update if there are changes
        if changes:
            changes["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            await db.notification_preferences.update_one(
                {"user_id": user_id},
                {"$set": changes}
            )
            updated_count += 1
            logger.debug(f"Updated preferences for user {user_id}")
    
    logger.info(f"Migration complete! Updated {updated_count} user preferences")
    
    # Also create default preferences for users who don't have any
    total_users = await db.users.count_documents({})
    users_with_prefs = await db.notification_preferences.count_documents({})
    users_without_prefs = total_users - users_with_prefs
    
    logger.info(f"Users with preferences: {users_with_prefs}/{total_users}")
    logger.info(f"Users without preferences: {users_without_prefs}")
    
    # Optionally create defaults for users without prefs
    # This can be done lazily when they first access settings


if __name__ == "__main__":
    # Run migration directly
    asyncio.run(migrate())
