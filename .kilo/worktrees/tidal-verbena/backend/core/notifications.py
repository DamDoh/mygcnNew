"""
Enhanced Notification utilities for GCN Backend
Integrates intelligent push scheduling with existing notification system
"""

import uuid
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from core.realtime_manager import realtime_manager, EventType
from core.database import db
from core.intelligent_push_scheduler import intelligent_push_scheduler, NotificationPriority

logger = logging.getLogger(__name__)


async def create_notification_enhanced(
    user_id: str,
    notif_type: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    related_id: Optional[str] = None,
    send_email: bool = True,
    priority: NotificationPriority = NotificationPriority.MEDIUM,
    silent: bool = False,
    data: Optional[Dict] = None
):
    """
    Enhanced notification creation with intelligent push scheduling
    
    Args:
        user_id: Target user ID
        notif_type: Type of notification
        title: Notification title
        message: Notification message
        link: Optional link for the notification
        related_id: Optional related entity ID
        send_email: Whether to send email
        priority: Notification priority (HIGH, MEDIUM, LOW, SILENT)
        silent: Whether this is a silent push (background sync)
        data: Additional data payload
    
    Returns:
        dict: Created notification document
    """
    try:
        # Create in-app notification document
        notif_doc = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "type": notif_type,
            "title": title,
            "message": message,
            "link": link,
            "related_id": related_id,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "priority": priority.value if hasattr(priority, 'value') else priority,
            "silent": silent,
            "metadata": data or {}
        }
        
        await db.notifications.insert_one(notif_doc)
        
        # Broadcast real-time notification via WebSocket
        asyncio.create_task(broadcast_notification(user_id, {
            "id": notif_doc["id"],
            "type": notif_type,
            "title": title,
            "message": message,
            "link": link,
            "created_at": notif_doc["created_at"]
        }))
        
        # Schedule intelligent push notification
        asyncio.create_task(
            _schedule_intelligent_push(
                user_id=user_id,
                title=title,
                message=message,
                notif_type=notif_type,
                priority=priority,
                silent=silent,
                link=link,
                data=data
            )
        )
        
        # Send email notification if enabled
        if send_email:
            asyncio.create_task(_send_email_notification(user_id, notif_type, title, message))
        
        return notif_doc
        
    except Exception as e:
        logger.error(f"Error creating enhanced notification: {e}")
        raise


async def _schedule_intelligent_push(
    user_id: str,
    title: str,
    message: str,
    notif_type: str,
    priority: NotificationPriority,
    silent: bool,
    link: Optional[str],
    data: Optional[Dict]
):
    """Schedule push notification using intelligent scheduler"""
    try:
        # Initialize scheduler with db if needed
        if intelligent_push_scheduler.db is None:
            intelligent_push_scheduler.db = db
        
        # Prepare data payload
        push_data = {
            "notification_id": str(uuid.uuid4()),
            "type": notif_type,
            "link": link or "/",
            **(data or {})
        }
        
        # Schedule the notification
        success = await intelligent_push_scheduler.schedule_notification(
            user_id=user_id,
            title=title,
            body=message[:200] if message else title,
            notification_type=notif_type,
            priority=priority,
            data=push_data,
            tag=f"gcn-{notif_type}",
            thread_id=f"thread-{notif_type}-{user_id}",
            silent=silent,
            content_available=silent,
            require_interaction=(priority == NotificationPriority.HIGH),
            renotify=(priority == NotificationPriority.HIGH)
        )
        
        if success:
            logger.debug(f"Intelligent push scheduled for {user_id}: {notif_type}")
        else:
            logger.debug(f"Push scheduling skipped for {user_id}: {notif_type}")
            
    except Exception as e:
        logger.error(f"Error in intelligent push scheduling: {e}")


async def broadcast_notification(user_id: str, notification_data: dict):
    """Broadcast a notification to a user via WebSocket"""
    try:
        await realtime_manager.send_to_user(
            user_id=user_id,
            event=EventType.NOTIFICATION_NEW.value,
            channel=f"user:{user_id}",
            data=notification_data
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast notification to {user_id}: {e}")


async def _send_email_notification(user_id: str, notif_type: str, title: str, message: str):
    """Send email notification to user based on preferences"""
    try:
        # Check user's notification preferences
        prefs = await db.notification_preferences.find_one({"user_id": user_id})
        
        email_enabled = prefs.get("email_enabled", True) if prefs else True
        
        if not email_enabled:
            return
        
        # Check type-specific preferences (same as old system)
        type_prefs = {
            "connection_request": prefs.get("connection_requests", True) if prefs else True,
            "connection_accepted": prefs.get("connection_requests", True) if prefs else True,
            "post_reaction": prefs.get("post_reactions", True) if prefs else True,
            "post_comment": prefs.get("post_comments", True) if prefs else True,
            "solution_vote": prefs.get("solution_votes", True) if prefs else True,
            "event_rsvp": prefs.get("event_rsvps", True) if prefs else True,
            "tier_upgrade": prefs.get("tier_updates", True) if prefs else True,
        }
        
        if not type_prefs.get(notif_type, True):
            return
        
        # Get user email
        user = await db.users.find_one({"id": user_id}, {"email": 1, "full_name": 1})
        if not user or not user.get("email"):
            return
        
        # Send email via email service
        try:
            from core.email_service import send_notification_email
            
            link_html = ""
            if link:
                link_html = f'<p><a href="{link}" style="color: #1a56db;">View Details</a></p>'
            
            html_content = f'''
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2 style="color: #1a56db;">{title}</h2>
                    <p style="font-size: 16px; color: #333;">{message}</p>
                    {link_html}
                    <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                    <p style="font-size: 12px; color: #888;">
                        You're receiving this because of your notification settings.
                        <a href="/settings/notifications">Manage notifications</a>
                    </p>
                </div>
            '''
            
            await send_notification_email(
                to_email=user["email"],
                subject=title,
                html_content=html_content
            )
        except Exception as e:
            logger.warning(f"Failed to send email notification: {e}")
    except Exception as e:
        logger.warning(f"Error in _send_email_notification: {e}")


# Keep old function for backward compatibility
async def create_notification(
    user_id: str,
    notif_type: str,
    title: str,
    message: str,
    link: str = None,
    related_id: str = None,
    send_email: bool = True
):
    """Legacy notification function - wraps enhanced version with default priority"""
    return await create_notification_enhanced(
        user_id=user_id,
        notif_type=notif_type,
        title=title,
        message=message,
        link=link,
        related_id=related_id,
        send_email=send_email,
        priority=NotificationPriority.MEDIUM,
        silent=False
    )
