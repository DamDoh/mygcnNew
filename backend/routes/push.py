"""
Push Notification Routes for GCN Backend
Handles push notification subscriptions and sending
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import uuid
import logging

from core.database import db
from core.auth import get_current_user
from core.push_service_enhanced import enhanced_push_service


router = APIRouter(prefix="/push", tags=["Push Notifications"])

logger = logging.getLogger(__name__)

# Simple in-memory rate limiter for admin endpoints
from collections import defaultdict
from datetime import datetime, timedelta

_silent_push_requests = defaultdict(list)  # admin_id -> [timestamps]
SILENT_PUSH_RATE_LIMIT = 10  # max 10 requests per minute per admin


class PushSubscriptionCreate(BaseModel):
    """Schema for creating a push notification subscription"""
    endpoint: str
    keys: dict  # p256dh, auth
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    platform: Optional[str] = None  # web, ios, android


class PushNotificationRequest(BaseModel):
    """Schema for sending a push notification"""
    user_id: str  # Target user ID (for admin/testing)
    title: str
    body: str
    icon: Optional[str] = None
    badge: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    actions: Optional[list] = None
    tag: Optional[str] = None
    require_interaction: bool = False
    renotify: bool = False


@router.post("/subscribe")
async def subscribe_push_notifications(
    subscription: PushSubscriptionCreate,
    current_user: dict = Depends(get_current_user)
):
    """Save push notification subscription (WebPush)"""
    user_id = current_user["id"]
    
    # Store subscription in database
    await db.push_subscriptions.update_one(
        {"user_id": user_id, "endpoint": subscription.endpoint},
        {
            "$set": {
                "user_id": user_id,
                "endpoint": subscription.endpoint,
                "keys": subscription.keys,
                "device_id": subscription.device_id,
                "device_name": subscription.device_name,
                "platform": subscription.platform,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    return {"message": "Push subscription saved"}


@router.delete("/unsubscribe")
async def unsubscribe_push_notifications(
    endpoint: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove push notification subscription"""
    user_id = current_user["id"]
    
    await db.push_subscriptions.delete_one({
        "user_id": user_id,
        "endpoint": endpoint
    })
    
    return {"message": "Push subscription removed"}


@router.post("/send")
async def send_push_notification(
    notification: PushNotificationRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Send a push notification to a user (admin/testing endpoint)"""
    # Check if user is admin
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only admins can send push notifications")
    
    # Get user's push subscriptions
    subscriptions = await db.push_subscriptions.find(
        {"user_id": notification.user_id}
    ).to_list(1000)
    
    if not subscriptions:
        raise HTTPException(status_code=404, detail="No push subscriptions found for user")
    
    # Send notifications in background
    background_tasks.add_task(
        send_push_to_subscriptions,
        subscriptions,
        notification.title,
        notification.body,
        notification.icon,
        notification.badge,
        notification.data,
        notification.actions,
        notification.tag,
        notification.require_interaction,
        notification.renotify
    )
    
    return {"message": f"Push notification queued for {len(subscriptions)} subscription(s)"}


async def send_push_to_subscriptions(
    subscriptions: list,
    title: str,
    body: str,
    icon: Optional[str] = None,
    badge: Optional[str] = None,
    data: Optional[Dict[str, Any]] = None,
    actions: Optional[list] = None,
    tag: Optional[str] = None,
    require_interaction: bool = False,
    renotify: bool = False
):
    """Send push notification to multiple subscriptions"""
    try:
        results = await enhanced_push_service.send_bulk_notifications(
            subscriptions,
            title,
            body,
            icon=icon,
            badge=badge,
            data=data,
            actions=actions,
            tag=tag,
            require_interaction=require_interaction,
            renotify=renotify
        )
        logger.info(f"Push notification results: {results}")
    except Exception as e:
        logger.error(f"Error sending push notifications: {e}")


@router.get("/vapid-public-key")
async def get_vapid_public_key():
    """Get VAPID public key for client-side subscription"""
    if not enhanced_push_service.vapid_public_key:
        raise HTTPException(status_code=500, detail="VAPID public key not configured")
    return {"publicKey": enhanced_push_service.vapid_public_key}


# Helper function to send push notifications from other parts of the app
async def send_push_notification_to_user(
    user_id: str,
    title: str,
    body: str,
    icon: Optional[str] = None,
    badge: Optional[str] = None,
    data: Optional[Dict[str, Any]] = None,
    actions: Optional[list] = None,
    tag: Optional[str] = None,
    require_interaction: bool = False,
    renotify: bool = False
):
    """Send push notification to a specific user"""
    # Get user's push subscriptions
    subscriptions = await db.push_subscriptions.find(
        {"user_id": user_id}
    ).to_list(1000)
    
    if not subscriptions:
        logger.warning(f"No push subscriptions found for user {user_id}")
        return False
    
    # Send notifications
    results = await enhanced_push_service.send_bulk_notifications(
        subscriptions,
        title,
        body,
        icon=icon,
        badge=badge,
        data=data,
        actions=actions,
        tag=tag,
        require_interaction=require_interaction,
        renotify=renotify
    )
    
    return results['success'] > 0

# ============== SILENT PUSH FOR BACKGROUND SYNC ==============

class SilentPushRequest(BaseModel):
    """Schema for sending silent push notifications"""
    user_id: str
    sync_type: str = "general"  # "general", "messages", "events", "contacts"
    priority: str = "normal"  # "high", "normal", "low"
    data: Optional[Dict[str, Any]] = None
    expiry: Optional[int] = 3600  # 1 hour default expiry


@router.post("/silent")
async def send_silent_push(
    request: SilentPushRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    Send a silent push notification to trigger background data sync
    Only admins can send silent pushes
    """
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only admins can send silent pushes")
    
    # Rate limiting: max 10 silent push requests per minute per admin
    admin_id = current_user["id"]
    now = datetime.now(timezone.utc)
    minute_ago = now - timedelta(minutes=1)
    
    # Clean old requests
    _silent_push_requests[admin_id] = [
        ts for ts in _silent_push_requests[admin_id] 
        if ts > minute_ago
    ]
    
    if len(_silent_push_requests[admin_id]) >= SILENT_PUSH_RATE_LIMIT:
        raise HTTPException(
            status_code=429, 
            detail="Rate limit exceeded: max 10 silent push requests per minute"
        )
    
    _silent_push_requests[admin_id].append(now)
    
    # Get user's push subscriptions
    subscriptions = await db.push_subscriptions.find(
        {"user_id": request.user_id}
    ).to_list(1000)
    
    if not subscriptions:
        raise HTTPException(status_code=404, detail="No push subscriptions found for user")
    
    # Prepare silent push data
    silent_data = {
        "sync_type": request.sync_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": "background_sync",
        **(request.data or {})
    }
    
    # Send silent push (content-available for APNS, priority normal for FCM)
    background_tasks.add_task(
        send_silent_push_to_subscriptions,
        subscriptions,
        silent_data,
        priority=request.priority,
        expiry=request.expiry
    )
    
    return {"message": f"Silent push queued for {len(subscriptions)} subscription(s)"}


async def send_silent_push_to_subscriptions(
    subscriptions: list,
    data: Dict[str, Any],
    priority: str = "normal",
    expiry: Optional[int] = None
):
    """Send silent push notification (no UI alert, just background sync)"""
    try:
        from core.intelligent_push_scheduler import NotificationPriority
        
        # Map priority string to enum
        priority_map = {
            "high": NotificationPriority.HIGH,
            "normal": NotificationPriority.MEDIUM,
            "low": NotificationPriority.LOW
        }
        prio = priority_map.get(priority, NotificationPriority.MEDIUM)
        
        # Send with content_available=True for silent delivery
        results = await enhanced_push_service.send_bulk_notifications(
            subscriptions,
            title="",  # Empty title for silent
            body="",   # Empty body for silent
            data={
                **data,
                "aps": {
                    "content-available": 1
                },
                "silent": True
            },
            tag="silent-sync",
            require_interaction=False,
            renotify=False
        )
        
        logger.info(f"Silent push results: {results}")
    except Exception as e:
        logger.error(f"Error sending silent push: {e}")


# Helper function to trigger background sync from other parts of the app
async def trigger_background_sync(
    user_id: str,
    sync_type: str = "general",
    data: Optional[Dict] = None
):
    """
    Trigger background data synchronization for a user via silent push
    
    Args:
        user_id: Target user ID
        sync_type: Type of sync (messages, events, contacts, etc.)
        data: Additional sync data
    """
    try:
        subscriptions = await db.push_subscriptions.find(
            {"user_id": user_id}
        ).to_list(1000)
        
        if not subscriptions:
            logger.debug(f"No push subscriptions for user {user_id}, skipping background sync")
            return False
        
        silent_data = {
            "sync_type": sync_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": "background_sync",
            **(data or {})
        }
        
        # Send silent push with low priority to conserve battery
        results = await enhanced_push_service.send_bulk_notifications(
            subscriptions,
            title="",
            body="",
            data={
                **silent_data,
                "silent": True,
                "priority": "low"
            },
            tag="background-sync",
            require_interaction=False,
            renotify=False
        )
        
        return results['success'] > 0
        
    except Exception as e:
        logger.error(f"Error triggering background sync for user {user_id}: {e}")
        return False
