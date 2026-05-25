"""
Notifications Routes for GCN Backend
Handles user notifications
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
import uuid

from core.database import db
from core.auth import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def get_notifications(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20):
    """Get user's notifications"""
    notifications = await db.notifications.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    unread_count = await db.notifications.count_documents({
        "user_id": current_user["id"],
        "read": False
    })
    
    return {"notifications": notifications, "unread_count": unread_count}


@router.post("/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read"""
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": current_user["id"]},
        {"$set": {"read": True}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Notification marked as read"}


@router.post("/mark-all-read")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_user)):
    """Mark all notifications as read"""
    await db.notifications.update_many(
        {"user_id": current_user["id"], "read": False},
        {"$set": {"read": True}}
    )
    return {"message": "All notifications marked as read"}


# ============== NOTIFICATION PREFERENCES (C9) ==============


@router.get("/preferences")
async def get_notification_preferences(current_user: dict = Depends(get_current_user)):
    """Get user's notification preferences"""
    settings = await db.notification_preferences.find_one(
        {"user_id": current_user["id"]},
        {"_id": 0}
    )
    return settings or {
        "user_id": current_user["id"],
        "email_enabled": True,
        "push_enabled": True,
        "connection_requests": True,
        "post_reactions": True,
        "new_messages": True,
        "solution_votes": True,
        "event_rsvps": True,
        "tier_updates": True,
        "weekly_digest": True
    }


@router.put("/preferences")
async def update_notification_preferences(
    prefs: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update user's notification preferences"""
    await db.notification_preferences.update_one(
        {"user_id": current_user["id"]},
        {"$set": {
            **prefs,
            "user_id": current_user["id"],
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        upsert=True
    )
    return {"message": "Preferences updated"}
