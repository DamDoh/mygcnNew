"""
Intelligent Push Notification Scheduler for GCN
Handles timezone-aware scheduling, user activity-based timing, quiet hours, and digest bundling
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from zoneinfo import ZoneInfo
# Note: Python 3.9+ built-in timezone support
from collections import defaultdict

logger = logging.getLogger(__name__)


class NotificationPriority(Enum):
    """Priority levels for push notifications"""
    HIGH = "high"          # Immediate delivery (messages, mentions)
    MEDIUM = "medium"      # Normal delivery (reactions, RSVPs)
    LOW = "low"           # Can be delayed (digests, weekly summaries)
    SILENT = "silent"      # Background sync only


class DigestFrequency(Enum):
    """Digest frequency options"""
    REAL_TIME = "realtime"  # No digest, immediate delivery
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class UserActivityLevel(Enum):
    """User activity levels for timing optimization"""
    ACTIVE = "active"      # Recently active (within 30 min)
    RECENT = "recent"      # Active today
    IDLE = "idle"         # Not seen today
    OFFLINE = "offline"   # Not seen for > 24h


class IntelligentPushScheduler:
    """
    Intelligent push notification scheduler that:
    - Respects user timezones
    - Avoids quiet hours
    - Adapts to user activity patterns
    - Bundles notifications into digests
    - Supports silent pushes for background sync
    """
    
    def __init__(self, push_service=None):
        # Import here to avoid circular dependency
        from core.push_service_enhanced import enhanced_push_service
        self.push_service = push_service or enhanced_push_service
        self.db = None  # Will be set by dependency injection
        
        # Default quiet hours (can be overridden by user prefs)
        self.DEFAULT_QUIET_HOURS_START = 22  # 10 PM
        self.DEFAULT_QUIET_HOURS_END = 7     # 7 AM
        
        # Activity windows (in user's local time)
        self.ACTIVE_WINDOW_HOURS = 3  # Consider user active for 3 hours after last activity
        
    async def initialize(self, db):
        """Initialize with database connection"""
        self.db = db
    
    async def schedule_notification(
        self,
        user_id: str,
        title: str,
        body: str,
        notification_type: str,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        data: Optional[Dict] = None,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        actions: Optional[List] = None,
        tag: Optional[str] = None,
        require_interaction: bool = False,
        renotify: bool = False,
        silent: bool = False,
        expiry: Optional[int] = None,
        thread_id: Optional[str] = None,
        collapse_key: Optional[str] = None,
        content_available: bool = False,
        mutable_content: bool = False,
    ) -> bool:
        """
        Schedule a push notification with intelligent timing
        
        Returns:
            bool: True if notification was scheduled/sent, False if suppressed
        """
        try:
            # Get user's notification preferences and profile
            user_prefs = await self._get_user_preferences(user_id)
            user_profile = await self._get_user_profile(user_id)
            
            if not user_prefs or not user_profile:
                logger.warning(f"Cannot schedule notification for user {user_id}: missing prefs or profile")
                return False
            
            # Check if push notifications are enabled
            if not user_prefs.get("push_enabled", True):
                logger.debug(f"Push disabled for user {user_id}")
                return False
            
            # Check type-specific push preference
            if not self._is_type_push_enabled(notification_type, user_prefs):
                logger.debug(f"Push disabled for type {notification_type} for user {user_id}")
                return False
            
            # Check if this should be a silent push
            if priority == NotificationPriority.SILENT or content_available:
                silent = True
                content_available = True
            
            # Check quiet hours (unless silent/high priority)
            if not silent and priority != NotificationPriority.HIGH:
                if await self._is_quiet_hours(user_id, user_profile, user_prefs):
                    logger.debug(f"Quiet hours for user {user_id}, deferring notification")
                    return await self._defer_notification(
                        user_id, title, body, notification_type, priority,
                        data, icon, badge, actions, tag, require_interaction,
                        renotify, content_available
                    )
            
            # Check user activity (for non-silent, non-high-priority)
            if not silent and priority == NotificationPriority.MEDIUM:
                optimal_time = await self._get_optimal_send_time(user_id, user_profile, user_prefs)
                if optimal_time and optimal_time > datetime.now(timezone.utc):
                    return await self._schedule_for_later(
                        user_id, title, body, notification_type, priority,
                        optimal_time, data, icon, badge, actions, tag,
                        require_interaction, renotify, content_available
                    )
            
            # Check digest bundling
            if not silent and user_prefs.get("digest_enabled", False):
                digest_freq = user_prefs.get("digest_frequency", "realtime")
                if digest_freq != "realtime":
                    return await self._add_to_digest(
                        user_id, title, body, notification_type, priority,
                        data, icon, badge, actions, tag, digest_freq
                    )
            
            # All checks passed - send immediately
            return await self._send_push_now(
                user_id, title, body, priority, data, icon, badge,
                actions, tag, require_interaction, renotify, silent,
                content_available, expiry, thread_id, collapse_key
            )
            
        except Exception as e:
            logger.error(f"Error scheduling notification for user {user_id}: {e}")
            return False
    
    async def _get_user_preferences(self, user_id: str) -> Optional[Dict]:
        """Get user's notification preferences"""
        if not self.db:
            return None
        prefs = await self.db.notification_preferences.find_one(
            {"user_id": user_id},
            {"_id": 0}
        )
        return prefs or {}
    
    async def _get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user's profile including timezone and activity"""
        if not self.db:
            return None
        profile = await self.db.users.find_one(
            {"id": user_id},
            {"_id": 0, "timezone": 1, "last_seen": 1, "is_online": 1, 
             "preferred_locale": 1, "event_reminders_enabled": 1}
        )
        return profile
    
    def _is_type_push_enabled(self, notif_type: str, prefs: Dict) -> bool:
        """Check if push is enabled for this notification type"""
        type_to_pref = {
            "message_received": "messages_push",
            "new_message": "messages_push",  # Direct messages
            "message_reaction": "reactions_push",
            "connection_request": "connection_requests_push",
            "connection_accepted": "connection_requests_push",
            "post_reaction": "post_reactions_push",
            "post_comment": "post_comments_push",
            "solution_vote": "solution_votes_push",
            "event_rsvp": "event_rsvps_push",
            "event_reminder": "event_reminders_push",
            "cohost_added": "cohosts_push",
            "event_updated": "event_updates_push",
            "event_cancelled": "event_updates_push",
            "mention": "mentions_push",
            "reply": "replies_push",
            "tier_upgrade": "tier_updates_push",
            "weekly_digest": "digest_push",
        }
        
        pref_key = type_to_pref.get(notif_type)
        if not pref_key:
            return True
        
        return prefs.get(pref_key, True)
    
    async def _is_quiet_hours(self, user_id: str, profile: Dict, prefs: Dict) -> bool:
        """Check if current time is within user's quiet hours"""
        try:
            user_tz_name = profile.get("timezone") or "UTC"
            user_tz = ZoneInfo(user_tz_name)
            
            now_user_tz = datetime.now(user_tz)
            current_hour = now_user_tz.hour
            
            quiet_start = prefs.get("quiet_hours_start", self.DEFAULT_QUIET_HOURS_START)
            quiet_end = prefs.get("quiet_hours_end", self.DEFAULT_QUIET_HOURS_END)
            quiet_enabled = prefs.get("quiet_hours_enabled", False)
            
            if not quiet_enabled:
                return False
            
            if quiet_start > quiet_end:
                if current_hour >= quiet_start or current_hour < quiet_end:
                    return True
            else:
                if quiet_start <= current_hour < quiet_end:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking quiet hours for user {user_id}: {e}")
            return False
    
    async def _get_optimal_send_time(self, user_id: str, profile: Dict, prefs: Dict) -> Optional[datetime]:
        """Determine optimal send time based on user activity"""
        try:
            if not self.db:
                return None
            
            is_active = await self._is_user_currently_active(user_id)
            if is_active:
                return None
            
            active_hours = await self._get_user_active_hours(user_id)
            if not active_hours:
                return None
            
            user_tz_name = profile.get("timezone") or "UTC"
            user_tz = ZoneInfo(user_tz_name)
            now_user_tz = datetime.now(user_tz)
            
            next_active = self._find_next_active_window(now_user_tz, active_hours, user_tz)
            if next_active and (next_active - now_user_tz).total_seconds() > 300:
                return next_active.astimezone(timezone.utc)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting optimal send time for user {user_id}: {e}")
            return None
    
    async def _is_user_currently_active(self, user_id: str) -> bool:
        """Check if user is currently active (online recently)"""
        if not self.db:
            return False
        
        try:
            cutoff = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
            presence = await self.db.user_presence.find_one({
                "user_id": user_id,
                "last_seen": {"$gte": cutoff},
                "status": {"$in": ["online", "away", "busy"]}
            })
            return presence is not None
        except Exception:
            return False
    
    async def _get_user_active_hours(self, user_id: str) -> List[int]:
        """Analyze user's historical activity to determine typical active hours"""
        if not self.db:
            return []
        
        try:
            thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            
            pipeline = [
                {
                    "$match": {
                        "user_id": user_id,
                        "last_seen": {"$gte": thirty_days_ago}
                    }
                },
                {
                    "$project": {
                        "hour": {"$hour": {"$dateFromString": {"dateString": "$last_seen"}}}
                    }
                },
                {
                    "$group": {
                        "_id": "$hour",
                        "count": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"count": -1}
                },
                {
                    "$limit": 8
                }
            ]
            
            results = await self.db.user_presence.aggregate(pipeline).to_list(8)
            active_hours = [r["_id"] for r in results]
            
            return sorted(active_hours)
            
        except Exception as e:
            logger.error(f"Error getting active hours for user {user_id}: {e}")
            return []
    
    def _find_next_active_window(self, now: datetime, active_hours: List[int], user_tz) -> Optional[datetime]:
        """Find the next active window from current time"""
        if not active_hours:
            return None
        
        current_hour = now.hour
        current_minute = now.minute
        
        next_hour = None
        for hour in sorted(active_hours):
            if hour > current_hour or (hour == current_hour and current_minute < 55):
                next_hour = hour
                break
        
        if next_hour is None:
            next_hour = active_hours[0]
            now += timedelta(days=1)
        return datetime(now.year, now.month, now.day, hour=next_hour, minute=0, second=0, microsecond=0, tzinfo=user_tz)
    
    async def _defer_notification(self, *args, **kwargs) -> bool:
        """Defer a notification due to quiet hours"""
        return False
    
    async def _schedule_for_later(self, *args, **kwargs) -> bool:
        """Schedule notification for later delivery"""
        return False
    
    async def _add_to_digest(self, user_id: str, title: str, body: str, 
                            notification_type: str, priority: NotificationPriority,
                            data: Optional[Dict], icon: Optional[str], 
                            badge: Optional[str], actions: Optional[List],
                            tag: Optional[str], digest_freq: str) -> bool:
        """Add notification to digest bundle"""
        try:
            if not self.db:
                return False
            
            digest_item = {
                "user_id": user_id,
                "type": notification_type,
                "title": title,
                "body": body,
                "data": data or {},
                "icon": icon,
                "badge": badge,
                "tag": tag,
                "priority": priority.value,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "digest_frequency": digest_freq
            }
            
            await self.db.digest_items.insert_one(digest_item)
            logger.debug(f"Added notification to {digest_freq} digest for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding to digest for user {user_id}: {e}")
            return False
    
    async def _send_push_now(
        self, user_id: str, title: str, body: str,
        priority: NotificationPriority, data: Optional[Dict],
        icon: Optional[str], badge: Optional[str],
        actions: Optional[List], tag: Optional[str],
        require_interaction: bool, renotify: bool,
        silent: bool, content_available: bool,
        expiry: Optional[int], thread_id: Optional[str],
        collapse_key: Optional[str]
    ) -> bool:
        """Send push notification immediately"""
        try:
            subscriptions = await self.db.push_subscriptions.find(
                {"user_id": user_id}
            ).to_list(1000)
            
            if not subscriptions:
                return False
            
            platform_options = self._get_platform_options(
                priority, silent, content_available, expiry,
                thread_id, collapse_key
            )
            
            results = await self.push_service.send_bulk_notifications(
                subscriptions,
                title=title,
                body=body[:200] if body else title,
                icon=icon,
                badge=badge,
                data={**(data or {}), **platform_options},
                actions=actions,
                tag=tag,
                require_interaction=require_interaction,
                renotify=renotify
            )
            
            success_rate = results['success'] / len(subscriptions) if subscriptions else 0
            logger.info(f"Push sent to {user_id}: {results['success']}/{len(subscriptions)} success ({success_rate:.1%})")
            
            if results.get('expired', 0) > 0:
                await self._cleanup_expired_subscriptions(user_id, subscriptions, results)
            
            return results['success'] > 0
            
        except Exception as e:
            logger.error(f"Error sending push to user {user_id}: {e}")
            return False
    
    def _get_platform_options(
        self, priority: NotificationPriority, silent: bool,
        content_available: bool, expiry: Optional[int],
        thread_id: Optional[str], collapse_key: Optional[str]
    ) -> Dict[str, Any]:
        """Get platform-specific push options"""
        options = {}
        
        # APNS options
        if priority == NotificationPriority.HIGH:
            options["apns_priority"] = 10
            options["apns_alert"] = True
        elif silent or priority == NotificationPriority.LOW:
            options["apns_priority"] = 5
            options["apns_content_available"] = content_available or silent
        else:
            options["apns_priority"] = 10
        
        # FCM options
        if priority == NotificationPriority.HIGH:
            options["fcm_priority"] = "high"
            options["fcm_android_priority"] = "high"
        elif silent or priority == NotificationPriority.LOW:
            options["fcm_priority"] = "normal"
            options["fcm_android_priority"] = "normal"
            options["fcm_content_available"] = content_available or silent
        else:
            options["fcm_priority"] = "high"
        
        if expiry:
            options["apns_expiration"] = int(datetime.now(timezone.utc).timestamp() + expiry)
            options["fcm_time_to_live"] = expiry
        
        if thread_id:
            options["apns_thread_id"] = thread_id
            options["fcm_android_thread"] = thread_id
        
        if collapse_key:
            options["fcm_collapse_key"] = collapse_key
        
        return options
    
    async def _cleanup_expired_subscriptions(self, user_id: str, subscriptions: List, results: Dict):
        """Remove expired push subscriptions"""
        logger.debug(f"User {user_id} has {results.get('expired', 0)} expired subscriptions")


# Global instance
intelligent_push_scheduler = IntelligentPushScheduler()
