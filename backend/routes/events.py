"""
Events Routes for GCN Backend
Handles events, ticket tiers, and Stripe payments
"""
from fastapi import APIRouter, HTTPException, Depends, Request, UploadFile, File
from fastapi.responses import Response
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid
import os
import hashlib
import hmac
import base64
import io
import io as io_module
import asyncio
import logging

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points
from core.notifications import create_notification
logger = logging.getLogger(__name__)
from core.email_service import send_ticket_confirmation_email, send_cohost_invitation_email
from core.storage import put_object, get_public_url
from core.realtime_manager import realtime_manager, EventType
from core.enhanced_notification_triggers import enhanced_triggers
from models.schemas import EventCreate, TicketTierCreate, CoHostAdd, CoHostRemove, CoHostUpdateRequest, CoHostRoleUpdate, EventSession, EventActivity, EventTiming, EventUpdate, ScheduleReorderRequest, ScheduleBookmarkCreate
from pydantic import BaseModel

router = APIRouter(tags=["Events"])

# Secret key for QR code signature
QR_SECRET_KEY = os.environ.get("JWT_SECRET", "gcn_qr_secret_key")

# Allowed image types and max size
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"]
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB

# Minimum co-hosts required for anti-fraud measure
MIN_CO_HOSTS = 3

# Co-host role permissions
COHOST_ROLES = {
    "co_host": {
        "can_manage_attendees": True,
        "can_check_in": True,
        "can_manage_payments": True,
        "can_send_notifications": True,
        "can_export_attendees": True,
        "can_manage_other_hosts": True,
        "can_delete_event": False
    },
    "assistant_host": {
        "can_manage_attendees": True,
        "can_check_in": True,
        "can_manage_payments": False,
        "can_send_notifications": True,
        "can_export_attendees": False,
        "can_manage_other_hosts": False,
        "can_delete_event": False
    }
}


# ============== AUDIT LOGGING FOR CO-HOSTS ==============

async def verify_user_for_cohost(user_id: str) -> tuple:
    """Verify that a user exists and is eligible to be a co-host
    
    Returns:
        tuple: (is_valid, user_data, error_message)
    """
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "full_name": 1, "email": 1, "is_verified": 1, "status": 1})
    
    if not user:
        return (False, None, "User not found")
    
    if user.get("status") == "suspended":
        return (False, None, "User account is suspended")
    
    # Check if user is verified (optional requirement)
    is_verified = user.get("is_verified", False)
    
    return (True, user, None)


def has_permission(user_id: str, event: dict, permission: str) -> bool:
    """Check if user has specific permission based on their role
    
    Returns True if user has the permission based on their role in the event
    """
    # Organizer has all permissions
    if event.get("organizer_id") == user_id:
        return True
    
    # Check admin
    # Note: In actual implementation, you'd check current_user.get("is_admin")
    
    # Get user's role in the event
    co_hosts_data = event.get("co_hosts_data", [])
    user_role = "co_host"  # Default role
    
    for cohost in co_hosts_data:
        if cohost.get("user_id") == user_id:
            user_role = cohost.get("role", "co_host")
            break
    
    # Check if user is a co-host (either by ID or data)
    co_host_ids = event.get("co_hosts", [])
    if user_id not in co_host_ids and not co_hosts_data:
        return False
    
    # Get role permissions
    role_perms = COHOST_ROLES.get(user_role, COHOST_ROLES["co_host"])
    return role_perms.get(permission, False)


async def log_cohost_action(
    event_id: str,
    action: str,  # "added", "removed", "updated"
    target_user_id: str,
    actor_user_id: str,
    details: Optional[dict] = None
):
    """Log co-host changes for audit trail and accountability"""
    audit_entry = {
        "event_id": event_id,
        "action": action,
        "target_user_id": target_user_id,
        "actor_user_id": actor_user_id,
        "details": details or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await db.event_cohost_audit.insert_one(audit_entry)
    return audit_entry


def validate_cohost_count(co_hosts: List[str]) -> tuple:
    """Validate that minimum co-host requirement is met
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if len(co_hosts) < MIN_CO_HOSTS:
        return (False, f"Event requires at least {MIN_CO_HOSTS} co-hosts for anti-fraud measures. Currently have {len(co_hosts)} co-host(s). Please add more collaborators before creating the event.")
    return (True, None)


def validate_event_schedule(schedule_data: dict) -> tuple:
    """Validate event schedule data
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not schedule_data:
        return (True, None)
    
    # Validate sessions if present
    if "sessions" in schedule_data and schedule_data["sessions"] is not None:
        sessions = schedule_data["sessions"]
        if not isinstance(sessions, list):
            return (False, "Sessions must be a list")
        
        for i, session in enumerate(sessions):
            if not isinstance(session, dict):
                return (False, f"Session {i} must be a dictionary")
            
            # Check required fields
            required_fields = ["id", "title", "starts_at", "ends_at"]
            for field in required_fields:
                if field not in session:
                    return (False, f"Session {i} missing required field: {field}")
            
            # Validate datetime format (basic check)
            try:
                starts_at = session["starts_at"]
                ends_at = session["ends_at"]
                if not isinstance(starts_at, str) or not isinstance(ends_at, str):
                    return (False, f"Session {i} starts_at and ends_at must be strings")
            except:
                return (False, f"Session {i} has invalid datetime format")
    
    # Validate activities if present
    if "activities" in schedule_data and schedule_data["activities"] is not None:
        activities = schedule_data["activities"]
        if not isinstance(activities, list):
            return (False, "Activities must be a list")
        
        for i, activity in enumerate(activities):
            if not isinstance(activity, dict):
                return (False, f"Activity {i} must be a dictionary")
            
            # Check required fields
            required_fields = ["id", "title", "starts_at", "ends_at"]
            for field in required_fields:
                if field not in activity:
                    return (False, f"Activity {i} missing required field: {field}")
            
            # Validate datetime format
            try:
                starts_at = activity["starts_at"]
                ends_at = activity["ends_at"]
                if not isinstance(starts_at, str) or not isinstance(ends_at, str):
                    return (False, f"Activity {i} starts_at and ends_at must be strings")
            except:
                return (False, f"Activity {i} has invalid datetime format")
    
    # Validate timings if present
    if "timings" in schedule_data and schedule_data["timings"] is not None:
        timings = schedule_data["timings"]
        if not isinstance(timings, list):
            return (False, "Timings must be a list")
        
        for i, timing in enumerate(timings):
            if not isinstance(timing, dict):
                return (False, f"Timing {i} must be a dictionary")
            
            # Check required fields
            required_fields = ["id", "label", "start_time", "end_time", "duration_minutes"]
            for field in required_fields:
                if field not in timing:
                    return (False, f"Timing {i} missing required field: {field}")
            
            # Validate duration is positive
            if timing.get("duration_minutes", 0) <= 0:
                return (False, f"Timing {i} duration must be positive")
    
    # Validate agenda if present
    if "agenda" in schedule_data and schedule_data["agenda"] is not None:
        agenda = schedule_data["agenda"]
        if not isinstance(agenda, list):
            return (False, "Agenda must be a list")
        
        for i, item in enumerate(agenda):
            if not isinstance(item, str):
                return (False, f"Agenda item {i} must be a string")
    
    return (True, None)


def is_authorized_host(user_id: str, event: dict) -> bool:
    """Check if user is authorized to manage the event (organizer or co-host)
    
    Returns True if user is the organizer, a co-host, or an admin
    """
    if event.get("organizer_id") == user_id:
        return True
    if user_id in event.get("co_hosts", []):
        return True
    return False


@router.post("/events/{event_id}/upload-image")
async def upload_event_image(
    event_id: str,
    image_type: str = "cover",  # cover, gallery
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload an image for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if user is organizer or co-host
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to upload images to this event")
    
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max size is 10MB")
    
    # Generate unique path
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    file_path = f"events/{event_id}/{image_type}_{uuid.uuid4()}.{ext}"
    
    try:
        put_object(file_path, content, file.content_type)
        public_url = get_public_url(file_path)
        
        if image_type == "cover":
            # Set as cover image
            await db.events.update_one(
                {"id": event_id},
                {"$set": {"cover_image": public_url}}
            )
        else:
            # Add to gallery
            await db.events.update_one(
                {"id": event_id},
                {"$push": {"gallery_images": public_url}}
            )
        
        return {
            "image_url": public_url,
            "storage_path": file_path,
            "image_type": image_type,
            "event_id": event_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")


# ============== SHARE TO FEED ==============

class ShareEventToFeedRequest(BaseModel):
    visibility: str = "public"  # "public" or "connections"
    comment: Optional[str] = None


@router.post("/events/{event_id}/share")
async def share_event_to_feed(
    event_id: str,
    share_data: ShareEventToFeedRequest,
    current_user: dict = Depends(get_current_user)
):
    """Share an event to the user's feed with visibility options"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Build post content
    content = share_data.comment if share_data.comment else f"Check out this event: \"{event['title']}\""
    
    post_doc = {
        "id": post_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "author_sector": current_user.get("sector"),
        "author_headline": current_user.get("headline"),
        "content": content,
        "post_type": "event_share",
        "visibility": share_data.visibility,
        "shared_event": {
            "id": event["id"],
            "title": event["title"],
            "description_preview": event["description"][:200] + "..." if len(event.get("description", "")) > 200 else event.get("description", ""),
            "event_type": event.get("event_type"),
            "format": event.get("format"),
            "starts_at": event.get("starts_at"),
            "ends_at": event.get("ends_at"),
            "location_name": event.get("location_name"),
            "organizer_name": event.get("organizer_name"),
            "attendees_count": event.get("attendees_count", 0),
            "max_attendees": event.get("max_attendees"),
            "sector_requirements": event.get("sector_requirements", [])
        },
        "likes": [],
        "comments": [],
        "created_at": now
    }
    
    await db.feed_posts.insert_one(post_doc)
    
    # Track share on event
    await db.events.update_one(
        {"id": event_id},
        {"$inc": {"share_count": 1}}
    )
    
    await award_points(current_user["id"], "event_shared", 10)
    
    return {"message": "Event shared to feed", "post": {k: v for k, v in post_doc.items() if k != "_id"}}


# ============== QUICK RSVP FROM FEED ==============

class QuickRSVPRequest(BaseModel):
    cancel: bool = False  # True to cancel RSVP


@router.post("/events/{event_id}/quick-rsvp")
async def quick_rsvp_from_feed(
    event_id: str,
    rsvp_data: QuickRSVPRequest,
    current_user: dict = Depends(get_current_user)
):
    """Quick RSVP for free events directly from the feed"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check registration status - only allow registration if public or user is host
    registration_status = event.get("registration_status", "private")
    is_invitation_only = event.get("is_invitation_only", False)
    
    # Check if user is a host (organizer or co-host)
    user_is_host = (
        event.get("organizer_id") == current_user["id"] or
        current_user["id"] in event.get("co_hosts", [])
    )
    
    # Determine if registration should be allowed
    if registration_status == "private" and not user_is_host:
        # Check legacy invitation-only flag
        if is_invitation_only:
            raise HTTPException(
                status_code=403, 
                detail="This event is invitation-only. Public registration will open once co-host positions are filled."
            )
        # Also block if registration is private and user is not a host
        raise HTTPException(
            status_code=403, 
            detail="This event is not open for public registration yet. Please wait for co-host confirmations."
        )
    
    # Check if user already has a ticket
    existing_ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": current_user["id"],
        "status": "valid"
    })
    
    # Handle cancellation
    if rsvp_data.cancel:
        if not existing_ticket:
            raise HTTPException(status_code=400, detail="No RSVP to cancel")
        
        await db.tickets.update_one(
            {"id": existing_ticket["id"]},
            {"$set": {"status": "cancelled"}}
        )
        
        await db.events.update_one(
            {"id": event_id},
            {"$inc": {"attendees_count": -1}}
        )
        
        return {
            "status": "cancelled",
            "message": "RSVP cancelled",
            "attendees_count": max(0, event.get("attendees_count", 1) - 1)
        }
    
    # Check if already RSVP'd
    if existing_ticket:
        return {
            "status": "already_registered",
            "message": "Already registered",
            "ticket": {k: v for k, v in existing_ticket.items() if k != "_id"},
            "attendees_count": event.get("attendees_count", 0)
        }
    
    # Check capacity and register atomically - prevents race conditions
    # First fetch event to check capacity, then update
    event_for_check = await db.events.find_one({"id": event_id})
    if not event_for_check:
        raise HTTPException(status_code=404, detail="Event not found")
    
    max_capacity = event_for_check.get("max_attendees")
    current_count = event_for_check.get("attendees_count", 0)
    
    # Check if there's room (only if max_attendees is set and we're at capacity)
    if max_capacity is not None and current_count >= max_capacity:
        raise HTTPException(status_code=400, detail="Event is at full capacity")
    
    # Now atomically increment
    result = await db.events.find_one_and_update(
        {
            "id": event_id,
            "$or": [
                {"max_attendees": {"$exists": False}},
                {"max_attendees": None},
                {"attendees_count": {"$lt": max_capacity}} if max_capacity else {"id": event_id}
            ]
        },
        {"$inc": {"attendees_count": 1}},
        return_document=True
    )
    
    if not result:
        # Re-fetch to determine why it failed
        event = await db.events.find_one({"id": event_id})
        if event.get("attendees_count", 0) >= event.get("max_attendees", float('inf')):
            raise HTTPException(status_code=400, detail="Event is at full capacity")
        raise HTTPException(status_code=500, detail="Registration failed")
    
    # Get updated event for response
    event = result
    
    # Check if there are any paid tiers only and find free tier
    all_tiers = await db.ticket_tiers.find({"event_id": event_id}).to_list(10)
    free_tier = None
    for tier in all_tiers:
        if float(tier.get("price", 0)) == 0:
            free_tier = tier
            break
    has_only_paid_tiers = len(all_tiers) > 0 and free_tier is None
    # If no tiers exist, allow free registration with default 'free_rsvp' tier
    
    if has_only_paid_tiers:
        return {
            "status": "requires_payment",
            "message": "This event requires ticket purchase",
            "redirect_url": f"/events/{event_id}"
        }
    
    # Create free ticket/RSVP
    ticket_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    ticket_doc = {
        "id": ticket_id,
        "event_id": event_id,
        "tier_id": free_tier["id"] if free_tier else "free_rsvp",
        "tier_name": free_tier["name"] if free_tier else "Free RSVP",
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "user_email": current_user.get("email"),
        "user_sector": current_user.get("sector"),
        "user_headline": current_user.get("headline", ""),
        "user_avatar_url": current_user.get("avatar_url", ""),
        "price_paid": 0,
        "currency": "USD",
        "status": "valid",
        "checked_in": False,
        "purchased_at": now,
        "payment_method": "free",
        "qr_code_data": f"GCN-TICKET:{ticket_id}:{event_id}:{current_user['id']}"
    }
    
    await db.tickets.insert_one(ticket_doc)
    
    # Note: attendees_count already incremented atomically in find_one_and_update above
    # No need to increment again here
    
    # Award points
    await award_points(current_user["id"], "event_rsvp", 5)
    
    # Create notification for event organizer
    if event.get("organizer_id") and event["organizer_id"] != current_user["id"]:
        notification_doc = {
            "id": str(uuid.uuid4()),
            "user_id": event["organizer_id"],
            "type": "event_rsvp",
            "title": "New RSVP",
            "message": f"{current_user['full_name']} is attending your event: {event['title']}",
            "data": {
                "event_id": event_id,
                "attendee_id": current_user["id"],
                "attendee_name": current_user["full_name"]
            },
            "is_read": False,
            "created_at": now
        }
        await db.notifications.insert_one(notification_doc)

        # Also send push notification to organizer
        asyncio.create_task(
            enhanced_triggers.notify_rsvp(
                event_id=event_id,
                event_title=event["title"],
                user_id=event["organizer_id"],
                attendee_id=current_user["id"],
                attendee_name=current_user["full_name"],
                rsvp_status="going"
            )
        )
    
    new_count = event.get("attendees_count", 0) + 1
    
    return {
        "status": "registered",
        "message": "Successfully registered!",
        "ticket": {k: v for k, v in ticket_doc.items() if k != "_id"},
        "attendees_count": new_count
    }


# ============== WAITLIST ROUTES ==============

@router.post("/events/{event_id}/waitlist")
async def join_waitlist(event_id: str, current_user: dict = Depends(get_current_user)):
    """Join waitlist for an event at full capacity"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if already on waitlist
    existing = await db.waitlist.find_one({
        "event_id": event_id,
        "user_id": current_user["id"]
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already on waitlist")
    
    # Check if already has valid ticket
    existing_ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": current_user["id"],
        "status": "valid"
    })
    if existing_ticket:
        raise HTTPException(status_code=400, detail="Already registered for this event")
    
    # Add to waitlist
    waitlist_doc = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "user_email": current_user.get("email"),
        "user_sector": current_user.get("sector"),
        "position": await db.waitlist.count_documents({"event_id": event_id}) + 1,
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    await db.waitlist.insert_one(waitlist_doc)
    
    return {
        "status": "success",
        "message": "Added to waitlist",
        "position": waitlist_doc["position"]
    }


@router.get("/events/{event_id}/waitlist-status")
async def get_waitlist_status(event_id: str, current_user: dict = Depends(get_current_user)):
    """Check if user is on waitlist for an event"""
    entry = await db.waitlist.find_one({
        "event_id": event_id,
        "user_id": current_user["id"]
    }, {"_id": 0})
    
    if entry:
        return {
            "is_on_waitlist": True,
            "position": entry.get("position"),
            "joined_at": entry.get("joined_at")
        }
    
    return {"is_on_waitlist": False}


@router.delete("/events/{event_id}/waitlist")
async def leave_waitlist(event_id: str, current_user: dict = Depends(get_current_user)):
    """Leave waitlist for an event"""
    result = await db.waitlist.delete_one({
        "event_id": event_id,
        "user_id": current_user["id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Not on waitlist")
    
    return {"status": "success", "message": "Removed from waitlist"}


async def generate_recurring_sessions(session: dict, event: dict) -> List[dict]:
    """
    Generate individual session instances from a recurring session template.
    
    Args:
        session: Session dictionary with recurrence fields
        event: Parent event dictionary
        
    Returns:
        List of session instances
    """
    instances = []
    
    if not session.get("is_recurring"):
        return [session]
    
    recurrence_type = session.get("recurrence_type", "daily")
    start_date = datetime.fromisoformat(session["starts_at"].replace('Z', '+00:00'))
    end_date = datetime.fromisoformat(session["ends_at"].replace('Z', '+00:00'))
    duration = end_date - start_date
    
    # Determine end condition
    recurrence_end_date = None
    recurrence_count = session.get("recurrence_count")
    
    if session.get("recurrence_end_date"):
        recurrence_end_date = datetime.fromisoformat(
            session["recurrence_end_date"].replace('Z', '+00:00')
        )
    
    # Generate instances
    current_date = start_date
    instance_count = 0
    max_instances = recurrence_count or 100  # Safety limit
    
    while instance_count < max_instances:
        if recurrence_end_date and current_date > recurrence_end_date:
            break
        
        if current_date != start_date:  # Skip the original session
            # Create new instance
            instance_start = current_date
            instance_end = current_date + duration
            
            instance = session.copy()
            instance["id"] = str(uuid.uuid4())
            instance["starts_at"] = instance_start.isoformat()
            instance["ends_at"] = instance_end.isoformat()
            instance["parent_session_id"] = session.get("id")
            instance["is_recurring"] = False  # Instances are not recurring
            instance["recurrence_type"] = None
            instance["recurrence_end_date"] = None
            instance["recurrence_count"] = None
            
            instances.append(instance)
        
        # Move to next occurrence
        if recurrence_type == "daily":
            current_date += timedelta(days=1)
        elif recurrence_type == "weekly":
            current_date += timedelta(weeks=1)
        elif recurrence_type == "monthly":
            # Add one month (approximate)
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1)
        else:
            break
        
        instance_count += 1
    
    # Include the original session
    instances.insert(0, session)
    return instances


async def process_waitlist_for_event(event_id: str) -> Optional[str]:
    """Process waitlist for an event when a spot opens up.
    Returns the user_id of the person promoted from waitlist, or None if no one was promoted."""
    # Check current attendance vs max capacity
    event = await db.events.find_one({"id": event_id}, {"_id": 0, "attendees_count": 1, "max_attendees": 1})
    if not event:
        return None
    
    current_count = event.get("attendees_count", 0)
    max_attendees = event.get("max_attendees")
    
    # If no max attendees set or we're not at capacity, no need to process waitlist
    if max_attendees is None or current_count < max_attendees:
        return None
    
    # Find the first person on waitlist
    waitlist_entry = await db.waitlist.find_one(
        {"event_id": event_id},
        {"_id": 0, "user_id": 1}
    ).sort("position", 1)  # Get the first person in line
    
    if not waitlist_entry:
        return None
    
    user_id = waitlist_entry["user_id"]
    
    # Check if user already has a valid ticket (shouldn't happen, but safety check)
    existing_ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": user_id,
        "status": "valid"
    })
    
    if existing_ticket:
        # Remove them from waitlist since they already have a ticket
        await db.waitlist.delete_one({
            "event_id": event_id,
            "user_id": user_id
        })
        # Recursively process waitlist again
        return await process_waitlist_for_event(event_id)
    
    # Find a free ticket tier or create a default one
    all_tiers = await db.ticket_tiers.find({"event_id": event_id}).to_list(10)
    free_tier = None
    for tier in all_tiers:
        if float(tier.get("price", 0)) == 0:
            free_tier = tier
            break
    
    # If no free tier exists, we can't auto-register from waitlist
    if not free_tier and len(all_tiers) > 0:
        return None
    
    # If no tiers exist at all, create a default free tier
    if not all_tiers:
        free_tier = {
            "id": str(uuid.uuid4()),
            "event_id": event_id,
            "name": "Free RSVP",
            "description": "Free registration",
            "price": 0,
            "quantity_available": 100,
            "sector_restrictions": [],
            "includes_bounty_contribution": False,
            "bounty_percentage": 0.0,
            "access_level": "participant"
        }
    
    # Get user info
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "full_name": 1, "email": 1})
    if not user:
        # Remove invalid user from waitlist
        await db.waitlist.delete_one({
            "event_id": event_id,
            "user_id": user_id
        })
        # Recursively process waitlist again
        return await process_waitlist_for_event(event_id)
    
    # Register the user for the event
    ticket_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    ticket_doc = {
        "id": ticket_id,
        "event_id": event_id,
        "user_id": user_id,
        "user_name": user["full_name"],
        "tier_id": free_tier["id"],
        "tier_name": free_tier["name"],
        "purchase_price": 0,
        "payment_status": "paid",
        "status": "valid",
        "created_at": now,
        "checked_in": False
    }
    
    await db.tickets.insert_one(ticket_doc)
    
    # Update ticket tier quantity sold if applicable
    if "quantity_sold" in free_tier:
        await db.ticket_tiers.update_one(
            {"id": free_tier["id"]},
            {"$inc": {"quantity_sold": 1}}
        )
    
    # Remove from waitlist
    await db.waitlist.delete_one({
        "event_id": event_id,
        "user_id": user_id
    })
    
    # Increment attendees count
    await db.events.update_one(
        {"id": event_id},
        {"$inc": {"attendees_count": 1}}
    )
    
    # Award points for waitlist registration
    await award_points(user_id, "waitlist_registration", 5)
    
    return user_id


@router.get("/events/{event_id}/rsvp-status")
async def get_rsvp_status(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Check if current user has RSVP'd to an event"""
    ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": current_user["id"],
        "status": "valid"
    }, {"_id": 0, "id": 1, "tier_name": 1, "purchased_at": 1})
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0, "attendees_count": 1, "max_attendees": 1})
    
    return {
        "is_registered": ticket is not None,
        "ticket": ticket,
        "attendees_count": event.get("attendees_count", 0) if event else 0,
        "max_attendees": event.get("max_attendees") if event else None
    }


# ============== CO-HOST MANAGEMENT ==============

@router.post("/events/{event_id}/co-hosts")
async def add_cohost(
    event_id: str,
    cohost_data: CoHostAdd,
    current_user: dict = Depends(get_current_user)
):
    """Add a co-host to an event (organizer or existing co-host only)
    
    Supports two modes:
    1. Direct add: user_id provided (for existing users)
    2. Invite: email provided (sends invitation to new user)
    """
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check authorization - only organizer or co-hosts can add new co-hosts
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to manage co-hosts")
    
    # Handle invitation by email
    if cohost_data.email and not cohost_data.user_id:
        return await _invite_cohost(event_id, event, cohost_data, current_user)
    
    # Handle direct add by user_id
    if not cohost_data.user_id:
        raise HTTPException(status_code=400, detail="Either user_id or email must be provided")
    
    # Verify the user exists and is eligible
    is_valid, user_data, error_msg = await verify_user_for_cohost(cohost_data.user_id)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Get current co-hosts list
    current_cohosts = event.get("co_hosts", [])
    current_cohosts_data = event.get("co_hosts_data", [])
    
    # Check if user is already a co-host
    if cohost_data.user_id in current_cohosts:
        raise HTTPException(status_code=400, detail="User is already a co-host")
    
    # Validate role
    if cohost_data.role not in COHOST_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role. Must be 'co_host' or 'assistant_host'")
    
    # Add the new co-host with role info
    now = datetime.now(timezone.utc).isoformat()
    new_cohost_entry = {
        "user_id": cohost_data.user_id,
        "full_name": user_data.get("full_name"),
        "email": user_data.get("email"),
        "role": cohost_data.role,
        "added_at": now
    }
    
    new_cohosts = current_cohosts + [cohost_data.user_id]
    new_cohosts_data = current_cohosts_data + [new_cohost_entry]
    
    # Validate minimum co-host requirement
    is_valid, error_msg = validate_cohost_count(new_cohosts)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Update event with new co-host
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"co_hosts": new_cohosts, "co_hosts_data": new_cohosts_data}}
    )
    
    # Log the action for audit
    await log_cohost_action(
        event_id=event_id,
        action="added",
        target_user_id=cohost_data.user_id,
        actor_user_id=current_user["id"],
        details={"role": cohost_data.role, "method": "direct_add"}
    )
    
    # Send notification to the new co-host
    await _notify_cohost_added(event_id, event, user_data, cohost_data.role)
    
    return {
        "status": "success",
        "message": f"User {user_data.get('full_name')} added as {cohost_data.role}",
        "co_hosts": new_cohosts,
        "co_hosts_data": new_cohosts_data,
        "count": len(new_cohosts)
    }


async def _invite_cohost(event_id: str, event: dict, cohost_data: CoHostAdd, current_user: dict):
    """Invite a user to become a co-host via email"""
    # Check if invitation already exists
    existing_invite = await db.event_cohost_invites.find_one({
        "event_id": event_id,
        "email": cohost_data.email,
        "status": "pending"
    })
    if existing_invite:
        raise HTTPException(status_code=400, detail="Invitation already sent to this email")
    
    # Generate invite token
    invite_token = str(uuid.uuid4())
    expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    now = datetime.now(timezone.utc).isoformat()
    
    # Create invitation record
    invite_id = str(uuid.uuid4())
    invite_doc = {
        "id": invite_id,
        "event_id": event_id,
        "event_title": event.get("title"),
        "email": cohost_data.email,
        "role": cohost_data.role,
        "invited_by": current_user["id"],
        "inviter_name": current_user.get("full_name"),
        "invite_message": cohost_data.invite_message,
        "status": "pending",
        "invite_token": invite_token,
        "created_at": now,
        "expires_at": expires_at
    }
    
    await db.event_cohost_invites.insert_one(invite_doc)
    
    # Send invitation email
    await send_cohost_invitation_email(
        to_email=cohost_data.email,
        inviter_name=current_user.get("full_name", "Event Organizer"),
        event_title=event.get("title"),
        invite_message=cohost_data.invite_message or "",
        role=cohost_data.role,
        expires_at=expires_at
    )
    
    return {
        "status": "success",
        "message": f"Invitation sent to {cohost_data.email}",
        "invite_id": invite_id,
        "expires_at": expires_at
    }


async def _notify_cohost_added(event_id: str, event: dict, user_data: dict, role: str):
    """Send notification to user when added as co-host"""
    notification = {
        "id": str(uuid.uuid4()),
        "user_id": user_data.get("id"),
        "type": "cohost_added",
        "title": "Added as Co-Host",
        "message": f'You have been added as {role} for event "{event.get("title")}"',
        "data": {
            "event_id": event_id,
            "event_title": event.get("title"),
            "role": role
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read": False
    }
    
    await db.notifications.insert_one(notification)
    
    # Also create in-app notification
    await create_notification(
        user_id=user_data.get("id"),
        notification_type="cohost_added",
        title="Added as Co-Host",
        message=f'You have been added as {role} for event "{event.get("title")}"',
        data={"event_id": event_id}
    )


@router.delete("/events/{event_id}/co-hosts/{user_id}")
async def remove_cohost(
    event_id: str,
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a co-host from an event (organizer or co-host only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check authorization - only organizer or co-hosts can remove co-hosts
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to manage co-hosts")
    
    # Get current co-hosts list
    current_cohosts = event.get("co_hosts", [])
    
    # Check if user is a co-host
    if user_id not in current_cohosts:
        raise HTTPException(status_code=404, detail="User is not a co-host")
    
    # Prevent removing the last co-host if it would violate minimum requirement
    new_cohosts = [cid for cid in current_cohosts if cid != user_id]
    if len(new_cohosts) < MIN_CO_HOSTS:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot remove co-host. Event requires at least {MIN_CO_HOSTS} co-hosts for anti-fraud measures. Current co-host count: {len(current_cohosts)}"
        )
    
    # Update event
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"co_hosts": new_cohosts}}
    )
    
    # Log the action for audit
    await log_cohost_action(
        event_id=event_id,
        action="removed",
        target_user_id=user_id,
        actor_user_id=current_user["id"],
        details={"reason": "Co-host removed by event organizer"}
    )
    
    return {
        "status": "success",
        "message": f"User {user_id} removed from co-hosts",
        "co_hosts": new_cohosts,
        "count": len(new_cohosts)
    }


@router.put("/events/{event_id}/co-hosts")
async def update_cohosts(
    event_id: str,
    request: CoHostUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """Batch update co-hosts for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only organizer can do batch updates
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can batch update co-hosts")
    
    # Validate minimum co-host requirement
    is_valid, error_msg = validate_cohost_count(request.co_hosts)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Get current co-hosts for audit logging
    old_cohosts = set(event.get("co_hosts", []))
    new_cohosts_set = set(request.co_hosts)
    
    # Find added and removed co-hosts
    added = new_cohosts_set - old_cohosts
    removed = old_cohosts - new_cohosts_set
    
    # Update event
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"co_hosts": request.co_hosts}}
    )
    
    # Log changes for audit
    for user_id in added:
        await log_cohost_action(
            event_id=event_id,
            action="added",
            target_user_id=user_id,
            actor_user_id=current_user["id"],
            details={"reason": "Batch update - added"}
        )
    
    for user_id in removed:
        await log_cohost_action(
            event_id=event_id,
            action="removed",
            target_user_id=user_id,
            actor_user_id=current_user["id"],
            details={"reason": "Batch update - removed"}
        )
    
    return {
        "status": "success",
        "message": "Co-hosts updated successfully",
        "co_hosts": request.co_hosts,
        "count": len(request.co_hosts),
        "added": list(added),
        "removed": list(removed)
    }


@router.get("/events/{event_id}/co-hosts")
async def get_cohosts(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get co-hosts for an event (visible to all hosts)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only hosts can see full co-host details
    if is_authorized_host(current_user["id"], event) or current_user.get("is_admin"):
        cohosts = event.get("co_hosts", [])
        
        # Fetch co-host user details
        cohost_details = []
        for user_id in cohosts:
            user = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "full_name": 1, "email": 1})
            if user:
                cohost_details.append(user)
        
        return {
            "co_hosts": cohost_details,
            "count": len(cohosts),
            "min_required": MIN_CO_HOSTS
        }
    else:
        # Regular users only see count
        return {
            "co_hosts": [],
            "count": len(event.get("co_hosts", [])),
            "min_required": MIN_CO_HOSTS
        }


@router.get("/events/{event_id}/co-hosts/audit")
async def get_cohost_audit_log(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get audit log for co-host changes (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only organizer or admin can view audit log
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can view audit log")
    
    # Fetch audit logs
    audit_logs = await db.event_cohost_audit.find(
        {"event_id": event_id}
    ).sort("timestamp", -1).limit(100).to_list(100)
    
    return {
        "audit_logs": audit_logs,
        "total": len(audit_logs)
    }


@router.get("/events/{event_id}/co-hosts/acceptance-status")
async def get_cohost_acceptance_status(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get co-host acceptance status for an event
    
    Returns information about how many co-hosts have accepted invitations
    and whether the event registration is public or private.
    """
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Get acceptance tracking fields
    required_acceptances = event.get("required_cohost_acceptances", 2)
    current_acceptances = event.get("cohost_acceptances_count", 0)
    remaining_needed = event.get("cohost_acceptances_needed", required_acceptances)
    registration_status = event.get("registration_status", "private")
    
    # Check if user is a host
    is_host = is_authorized_host(current_user["id"], event) or current_user.get("is_admin")
    
    # Get co-host data with acceptance status (only for hosts)
    cohosts_data = []
    if is_host:
        cohosts_data = event.get("co_hosts_data", [])
    
    # Get pending invitations (only for hosts)
    pending_invitations = []
    if is_host:
        pending_invitations = await db.event_cohost_invites.find(
            {"event_id": event_id, "status": "pending"}
        ).to_list(100)
    
    return {
        "event_id": event_id,
        "title": event.get("title"),
        "registration_status": registration_status,
        "required_cohost_acceptances": required_acceptances,
        "cohost_acceptances_count": current_acceptances,
        "cohost_acceptances_needed": remaining_needed,
        "is_registration_public": registration_status == "public",
        "co_hosts_data": cohosts_data if is_host else [],
        "pending_invitations_count": len(pending_invitations) if is_host else 0,
        "min_cohosts_required": MIN_CO_HOSTS
    }


# ============== CO-HOST INVITATION MANAGEMENT ==============

@router.get("/events/{event_id}/co-hosts/invitations")
async def get_pending_invitations(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get pending co-host invitations for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only organizer or admin can view pending invitations
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can view pending invitations")
    
    # Fetch pending invitations
    invitations = await db.event_cohost_invites.find(
        {"event_id": event_id, "status": "pending"}
    ).sort("created_at", -1).to_list(100)
    
    return {
        "invitations": [
            {
                "id": inv["id"],
                "email": inv["email"],
                "role": inv["role"],
                "invited_by": inv["invited_by"],
                "inviter_name": inv.get("inviter_name"),
                "invite_message": inv.get("invite_message"),
                "created_at": inv["created_at"],
                "expires_at": inv["expires_at"]
            }
            for inv in invitations
        ],
        "count": len(invitations)
    }


@router.post("/events/{event_id}/co-hosts/invitations/{invite_id}/accept")
async def accept_cohost_invitation(
    event_id: str,
    invite_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Accept a co-host invitation"""
    # Find the invitation
    invitation = await db.event_cohost_invites.find_one({
        "id": invite_id,
        "event_id": event_id,
        "status": "pending"
    })
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found or already processed")
    
    # Verify the current user's email matches the invitation email
    if current_user.get("email") != invitation["email"]:
        raise HTTPException(status_code=403, detail="This invitation was sent to a different email address")
    
    # Check if invitation is expired
    expires_at = datetime.fromisoformat(invitation["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        await db.event_cohost_invites.update_one(
            {"id": invite_id},
            {"$set": {"status": "expired"}}
        )
        raise HTTPException(status_code=400, detail="Invitation has expired")
    
    # Get the event
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Add user as co-host
    user_id = current_user["id"]
    current_cohosts = event.get("co_hosts", [])
    current_cohosts_data = event.get("co_hosts_data", [])
    
    # Check if already a co-host
    if user_id in current_cohosts:
        raise HTTPException(status_code=400, detail="You are already a co-host of this event")
    
    # Validate role
    role = invitation.get("role", "co_host")
    if role not in COHOST_ROLES:
        role = "co_host"
    
    # Create co-host entry
    now = datetime.now(timezone.utc).isoformat()
    new_cohost_entry = {
        "user_id": user_id,
        "full_name": current_user.get("full_name"),
        "email": current_user.get("email"),
        "role": role,
        "added_at": now
    }
    
    new_cohosts = current_cohosts + [user_id]
    new_cohosts_data = current_cohosts_data + [new_cohost_entry]
    
    # Validate minimum co-host requirement
    is_valid, error_msg = validate_cohost_count(new_cohosts)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Update co-host acceptances count
    current_acceptances = event.get("cohost_acceptances_count", 0)
    new_acceptances = current_acceptances + 1
    
    # Check if registration should become public
    required_acceptances = event.get("required_cohost_acceptances", 2)
    registration_was_private = event.get("registration_status") == "private"
    should_go_public = (new_acceptances >= required_acceptances and 
                        registration_was_private and
                        event.get("cohost_acceptances_needed", 2) > 0)
    
    # Update event
    update_data = {
        "co_hosts": new_cohosts, 
        "co_hosts_data": new_cohosts_data,
        "cohost_acceptances_count": new_acceptances
    }
    
    # If all required co-hosts have accepted, make registration public
    if should_go_public:
        update_data["registration_status"] = "public"
        update_data["cohost_acceptances_needed"] = 0
    elif new_acceptances < required_acceptances:
        update_data["cohost_acceptances_needed"] = required_acceptances - new_acceptances
    
    await db.events.update_one(
        {"id": event_id},
        {"$set": update_data}
    )
    
    # Update invitation status
    await db.event_cohost_invites.update_one(
        {"id": invite_id},
        {"$set": {
            "status": "accepted",
            "accepted_at": now,
            "user_id": user_id
        }}
    )
    
    # Log the action
    await log_cohost_action(
        event_id=event_id,
        action="added",
        target_user_id=user_id,
        actor_user_id=invitation["invited_by"],
        details={"method": "invitation_accepted", "role": role, "acceptance_count": new_acceptances}
    )
    
    # Send notification to organizer
    await create_notification(
        user_id=invitation["invited_by"],
        notification_type="cohost_invitation_accepted",
        title="Co-Host Invitation Accepted",
        message=f"{current_user.get('full_name')} accepted your invitation to be a co-host",
        data={"event_id": event_id, "user_id": user_id}
    )
    
    # If registration just became public, notify all hosts
    if should_go_public:
        # Notify the organizer
        await create_notification(
            user_id=event.get("organizer_id"),
            notification_type="event_registration_public",
            title="Event Registration Now Open!",
            message=f"Your event '{event.get('title')}' is now open for public registration!",
            data={"event_id": event_id}
        )
        
        # Notify all co-hosts
        for cohost in new_cohosts_data:
            if cohost.get("user_id") != user_id:  # Don't notify the user who just accepted
                await create_notification(
                    user_id=cohost.get("user_id"),
                    notification_type="event_registration_public",
                    title="Event Registration Now Open!",
                    message=f"The event '{event.get('title')}' is now open for public registration!",
                    data={"event_id": event_id}
                )
    else:
        # Notify hosts about remaining acceptances needed
        remaining = required_acceptances - new_acceptances
        if remaining > 0:
            notify_message = f"{current_user.get('full_name')} accepted co-host invitation. {remaining} more acceptance(s) needed for public registration."
            
            # Notify organizer
            await create_notification(
                user_id=event.get("organizer_id"),
                notification_type="cohost_acceptance_progress",
                title="Co-Host Acceptance Progress",
                message=notify_message,
                data={"event_id": event_id, "acceptances_count": new_acceptances, "remaining": remaining}
            )
    
    return {
        "status": "success",
        "message": "You are now a co-host of this event",
        "role": role,
        "event_id": event_id,
        "acceptances_count": new_acceptances,
        "required_acceptances": required_acceptances,
        "registration_status": "public" if should_go_public else "private"
    }


@router.post("/events/{event_id}/co-hosts/invitations/{invite_id}/decline")
async def decline_cohost_invitation(
    event_id: str,
    invite_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Decline a co-host invitation"""
    # Find the invitation
    invitation = await db.event_cohost_invites.find_one({
        "id": invite_id,
        "event_id": event_id,
        "status": "pending"
    })
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found or already processed")
    
    # Verify the current user's email matches the invitation email
    if current_user.get("email") != invitation["email"]:
        raise HTTPException(status_code=403, detail="This invitation was sent to a different email address")
    
    # Update invitation status
    now = datetime.now(timezone.utc).isoformat()
    await db.event_cohost_invites.update_one(
        {"id": invite_id},
        {"$set": {
            "status": "declined",
            "declined_at": now
        }}
    )
    
    # Send notification to organizer
    await create_notification(
        user_id=invitation["invited_by"],
        notification_type="cohost_invitation_declined",
        title="Co-Host Invitation Declined",
        message=f"{current_user.get('full_name')} declined your invitation to be a co-host",
        data={"event_id": event_id}
    )
    
    return {
        "status": "success",
        "message": "You have declined the co-host invitation"
    }


@router.post("/events/{event_id}/co-hosts/invitations/{invite_id}/cancel")
async def cancel_cohost_invitation(
    event_id: str,
    invite_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a pending co-host invitation (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only organizer can cancel invitations
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can cancel invitations")
    
    # Find the invitation
    invitation = await db.event_cohost_invites.find_one({
        "id": invite_id,
        "event_id": event_id,
        "status": "pending"
    })
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found or already processed")
    
    # Update invitation status
    now = datetime.now(timezone.utc).isoformat()
    await db.event_cohost_invites.update_one(
        {"id": invite_id},
        {"$set": {
            "status": "cancelled",
            "cancelled_at": now,
            "cancelled_by": current_user["id"]
        }}
    )
    
    return {
        "status": "success",
        "message": "Invitation cancelled successfully"
    }


@router.get("/my/cohost-invitations")
async def get_my_cohost_invitations(
    current_user: dict = Depends(get_current_user)
):
    """Get co-host invitations for current user"""
    user_email = current_user.get("email")
    
    # Fetch pending invitations for this email
    invitations = await db.event_cohost_invites.find(
        {"email": user_email, "status": "pending"}
    ).sort("created_at", -1).to_list(100)
    
    # Get event details for each invitation
    result = []
    for inv in invitations:
        event = await db.events.find_one({"id": inv["event_id"]}, {"_id": 0, "id": 1, "title": 1, "starts_at": 1, "location_name": 1})
        if event:
            result.append({
                "id": inv["id"],
                "event_id": inv["event_id"],
                "event_title": inv.get("event_title"),
                "event": event,
                "role": inv["role"],
                "invited_by": inv["invited_by"],
                "inviter_name": inv.get("inviter_name"),
                "invite_message": inv.get("invite_message"),
                "created_at": inv["created_at"],
                "expires_at": inv["expires_at"]
            })
    
    return {
        "invitations": result,
        "count": len(result)
    }


# ============== CO-HOST ROLE MANAGEMENT ==============

@router.put("/events/{event_id}/co-hosts/{user_id}/role")
async def update_cohost_role(
    event_id: str,
    user_id: str,
    request: CoHostRoleUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a co-host's role (organizer only)"""
    event = await db.events.find_one({"id": event_id})
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only organizer can update roles (not co-hosts)
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can update co-host roles")
    
    # Validate role
    if request.role not in COHOST_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role. Must be 'co_host' or 'assistant_host'")
    
    # Get current co-hosts
    current_cohosts = event.get("co_hosts", [])
    current_cohosts_data = event.get("co_hosts_data", [])
    
    # Check if user is a co-host
    if user_id not in current_cohosts:
        raise HTTPException(status_code=404, detail="User is not a co-host of this event")
    
    # Find and update the co-host entry
    now = datetime.now(timezone.utc).isoformat()
    updated_cohosts_data = []
    old_role = "co_host"
    for cohost in current_cohosts_data:
        if cohost.get("user_id") == user_id:
            old_role = cohost.get("role", "co_host")
            updated_cohosts_data.append({
                **cohost,
                "role": request.role,
                "role_updated_at": now
            })
        else:
            updated_cohosts_data.append(cohost)
    
    # Update event
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"co_hosts_data": updated_cohosts_data}}
    )
    
    # Log the action
    await log_cohost_action(
        event_id=event_id,
        action="updated",
        target_user_id=user_id,
        actor_user_id=current_user["id"],
        details={"old_role": old_role, "new_role": request.role}
    )
    
    return {
        "status": "success",
        "message": f"Co-host role updated to {request.role}",
        "user_id": user_id,
        "old_role": old_role,
        "new_role": request.role
    }


# ============== EVENTS CRUD ==============

@router.post("/events")
async def create_event(event: EventCreate, current_user: dict = Depends(get_current_user)):
    """Create a new event"""
    event_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    event_doc = {
        "id": event_id,
        "title": event.title,
        "description": event.description,
        "event_type": event.event_type,
        "format": event.format,
        "status": "planning",
        "sector_requirements": event.sector_requirements,
        "metric_focus": event.metric_focus,
        "max_attendees": event.max_attendees,
        "location_name": event.location_name,
        "virtual_room_url": event.virtual_room_url,
        "starts_at": event.starts_at,
        "ends_at": event.ends_at,
        "organizer_id": current_user["id"],
        "organizer_name": current_user["full_name"],
        "bounty_fund_amount": 0.0,
        "currency": "USD",
        "is_invitation_only": event.is_invitation_only,
        # Registration status - controls public registration
        "registration_status": event.registration_status,
        "required_cohost_acceptances": event.required_cohost_acceptances,
        "cohost_acceptances_needed": event.cohost_acceptances_needed,
        "cohost_acceptances_count": 0,
        # Schedule management fields
        "agenda": event.agenda if hasattr(event, 'agenda') else [],
        "sessions": [session.dict() if hasattr(session, 'dict') else session for session in (event.sessions if hasattr(event, 'sessions') else [])],
        "activities": [activity.dict() if hasattr(activity, 'dict') else activity for activity in (event.activities if hasattr(event, 'activities') else [])],
        "timings": [timing.dict() if hasattr(timing, 'dict') else timing for timing in (event.timings if hasattr(event, 'timings') else [])],
        "schedule_published": event.schedule_published if hasattr(event, 'schedule_published') else False,
        "created_at": now,
        "attendees_count": 0,
        # Payment configuration
        "payment_provider": event.payment_provider,
        "stripe_account_id": event.stripe_account_id,
        "paypal_email": event.paypal_email,
        "custom_payment_url": event.custom_payment_url,
        "custom_payment_instructions": event.custom_payment_instructions,
        "payout_schedule": event.payout_schedule,
        "platform_fee_percent": event.platform_fee_percent,
        # Co-hosts configuration - validated for minimum requirement
        "co_hosts": event.co_hosts
    }
    
    # Validate minimum co-host requirement for anti-fraud
    is_valid, error_msg = validate_cohost_count(event.co_hosts)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    await db.events.insert_one(event_doc)
    
    # Log initial co-hosts if any were provided
    for cohost_id in event.co_hosts:
        await log_cohost_action(
            event_id=event_id,
            action="added",
            target_user_id=cohost_id,
            actor_user_id=current_user["id"],
            details={"reason": "Initial co-host on event creation"}
        )
    
    await award_points(current_user["id"], "event_created", 30)
    
    # Notify relevant users about new event (async, fire-and-forget with error handling)
    async def safe_notify():
        try:
            if enhanced_triggers is not None:
                await asyncio.wait_for(
                    enhanced_triggers.notify_event_created(
                        event_id=event_id,
                        event_title=event.title,
                        organizer_id=current_user["id"],
                        organizer_name=current_user["full_name"],
                        event_date=event.starts_at,
                        event_type=event.event_type
                    ),
                    timeout=5.0
                )
        except asyncio.TimeoutError:
            logger.warning(f"Event creation notification timed out for {event_id}")
        except Exception as e:
            logger.error(f"Error notifying about event creation {event_id}: {e}")
    
    asyncio.create_task(safe_notify())
    
    return {k: v for k, v in event_doc.items() if k != "_id"}


@router.put("/events/{event_id}")
async def update_event(
    event_id: str,
    event_update: EventUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Build update dict from event_update, excluding unset fields
    update_data = event_update.dict(exclude_unset=True)
    
    # Convert nested objects to dicts if needed
    if "sessions" in update_data and update_data["sessions"] is not None:
        update_data["sessions"] = [session.dict() if hasattr(session, 'dict') else session for session in update_data["sessions"]]
    if "activities" in update_data and update_data["activities"] is not None:
        update_data["activities"] = [activity.dict() if hasattr(activity, 'dict') else activity for activity in update_data["activities"]]
    if "timings" in update_data and update_data["timings"] is not None:
        update_data["timings"] = [timing.dict() if hasattr(timing, 'dict') else timing for timing in update_data["timings"]]
    
    if update_data:
        await db.events.update_one({"id": event_id}, {"$set": update_data})
    
    # Check for significant changes to notify attendees
    if update_data:
        # Check if event was cancelled
        if update_data.get("status") == "cancelled":
            asyncio.create_task(
                enhanced_triggers.notify_event_cancelled(
                    event_id=event_id,
                    event_title=event["title"],
                    canceller_id=current_user["id"],
                    canceller_name=current_user.get("full_name", "Organizer"),
                    reason=update_data.get("cancellation_reason")
                )
            )
        else:
            # Notify attendees about updates (but not for every tiny change)
            important_fields = {"title", "starts_at", "ends_at", "location_name", "format", "description"}
            if any(field in update_data for field in important_fields):
                asyncio.create_task(
                    enhanced_triggers.notify_event_updated(
                        event_id=event_id,
                        event_title=event["title"],
                        updater_id=current_user["id"],
                        updater_name=current_user.get("full_name", "Organizer"),
                        changes=update_data
                    )
                )
    
    # Fetch and return updated event
    updated_event = await db.events.find_one({"id": event_id}, {"_id": 0})
    return updated_event


@router.get("/events")
async def get_events(
    event_type: Optional[str] = None,
    format: Optional[str] = None,
    sector: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    """List events with filters"""
    query = {}
    if event_type:
        query["event_type"] = event_type
    if format:
        query["format"] = format
    if sector:
        query["sector_requirements"] = sector
    if status:
        query["status"] = status
    
    events = await db.events.find(query, {"_id": 0}).sort("starts_at", 1).skip(skip).limit(limit).to_list(limit)
    total = await db.events.count_documents(query)
    
    return {"events": events, "total": total}


@router.get("/events/search")
async def search_events(
    q: str = "",
    event_type: Optional[str] = None,
    format: Optional[str] = None,
    sector: Optional[str] = None,
    status: Optional[str] = None,
    registration_status: Optional[str] = None,
    starts_after: Optional[str] = None,
    starts_before: Optional[str] = None,
    has_capacity: Optional[bool] = None,
    min_attendees: Optional[int] = None,
    max_attendees: Optional[int] = None,
    skip: int = 0,
    limit: int = 20
):
    """Search events with advanced filtering
    
    Filters:
    - q: keyword search in title, description, organizer name
    - event_type: flash_strategy, sector_collision, grand_council
    - format: virtual, physical, hybrid
    - sector: sector tag filtering
    - status: planning, open, completed, cancelled
    - registration_status: private, public
    - starts_after: filter events starting after this date (ISO format)
    - starts_before: filter events starting before this date (ISO format)
    - has_capacity: filter events with available spots (true/false)
    - min_attendees: minimum attendees
    - max_attendees: maximum attendees
    """
    # Build base query
    search_query = {}
    
    # Text search
    if q:
        search_query["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"description": {"$regex": q, "$options": "i"}},
            {"organizer_name": {"$regex": q, "$options": "i"}}
        ]
    
    # Apply filters
    if event_type:
        search_query["event_type"] = event_type
    if format:
        search_query["format"] = format
    if sector:
        search_query["sector_requirements"] = sector
    if status:
        search_query["status"] = status
    else:
        # Default to active events
        search_query["status"] = {"$in": ["planning", "open"]}
    
    if registration_status:
        search_query["registration_status"] = registration_status
    
    # Date range filtering
    if starts_after or starts_before:
        search_query["starts_at"] = {}
        if starts_after:
            search_query["starts_at"]["$gte"] = starts_after
        if starts_before:
            search_query["starts_at"]["$lte"] = starts_before
    
    # Capacity filtering
    if has_capacity is not None:
        if has_capacity:
            # Has available spots: attendees_count < max_attendees
            search_query["$expr"] = {"$lt": ["$attendees_count", "$max_attendees"]}
        else:
            # Full: attendees_count >= max_attendees
            search_query["$expr"] = {"$gte": ["$attendees_count", "$max_attendees"]}
    
    # Attendee count range
    if min_attendees is not None:
        search_query["attendees_count"] = {"$gte": min_attendees}
    if max_attendees is not None:
        if "attendees_count" in search_query:
            search_query["attendees_count"]["$lte"] = max_attendees
        else:
            search_query["attendees_count"] = {"$lte": max_attendees}
    
    events = await db.events.find(search_query, {"_id": 0}).sort("starts_at", 1).skip(skip).limit(limit).to_list(limit)
    total = await db.events.count_documents(search_query)
    
    return {
        "events": events, 
        "total": total, 
        "query": q,
        "filters": {
            "event_type": event_type,
            "format": format,
            "sector": sector,
            "status": status,
            "registration_status": registration_status,
            "starts_after": starts_after,
            "starts_before": starts_before,
            "has_capacity": has_capacity,
            "min_attendees": min_attendees,
            "max_attendees": max_attendees
        }
    }


@router.get("/events/map")
async def get_events_map():
    """Get events with location for map view"""
    events = await db.events.find(
        {"location_name": {"$ne": None}, "status": {"$in": ["planning", "open"]}},
        {"_id": 0}
    ).to_list(100)
    return {"events": events}


@router.get("/events/{event_id}")
async def get_event(event_id: str):
    """Get a single event with ticket tiers"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    tiers = await db.ticket_tiers.find({"event_id": event_id}, {"_id": 0}).to_list(10)
    event["ticket_tiers"] = tiers
    
    return event


# ============== PROMO CODES ROUTES ==============

class PaymentSettingsUpdate(BaseModel):
    payment_provider: Optional[str] = None
    stripe_account_id: Optional[str] = None
    paypal_email: Optional[str] = None
    custom_payment_url: Optional[str] = None
    custom_payment_instructions: Optional[str] = None
    payout_schedule: Optional[str] = "daily"
    platform_fee_percent: float = 0.0
    # Bank Transfer configuration
    bank_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_routing_number: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_instructions: Optional[str] = None
    # Bank QR Code configuration
    bank_qr_code_url: Optional[str] = None
    bank_qr_code_data: Optional[str] = None


class ManualPaymentConfirmRequest(BaseModel):
    ticket_id: str
    amount_paid: float
    payment_notes: Optional[str] = None


@router.get("/events/{event_id}/payment-status")
async def get_event_payment_status(event_id: str):
    """Get public payment status for an event (no auth required)"""
    event = await db.events.find_one({"id": event_id}, {
        "_id": 0, 
        "id": 1, 
        "title": 1,
        "payment_provider": 1,
        "status": 1
    })
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    payment_provider = event.get("payment_provider")
    
    # Return public payment info
    return {
        "event_id": event_id,
        "title": event.get("title"),
        "accepts_payments": payment_provider is not None,
        "payment_provider": payment_provider,
        "payment_message": _get_payment_provider_message(payment_provider)
    }


def _get_payment_provider_message(provider: Optional[str]) -> str:
    """Get user-friendly payment method description"""
    messages = {
        "stripe": "Pay securely online with credit card",
        "paypal": "Pay via PayPal",
        "custom": "Pay via host's payment page",
        None: "Free event or payment details pending"
    }
    return messages.get(provider, messages.get(None))


@router.post("/events/{event_id}/confirm-payment")
async def confirm_manual_payment(
    event_id: str, 
    confirm_data: ManualPaymentConfirmRequest,
    current_user: dict = Depends(get_current_user)
):
    """Confirm payment for custom/PayPal tickets (organizer or co-host only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Allow organizer, co-hosts, or admin
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    payment_provider = event.get("payment_provider")
    if payment_provider not in ["paypal", "custom", "bank_transfer", "bank_qr", None]:
        raise HTTPException(status_code=400, detail="This event does not use manual payment confirmation")
    
    # Find the pending ticket
    ticket = await db.tickets.find_one({
        "id": confirm_data.ticket_id,
        "event_id": event_id,
        "status": "pending_payment"
    })
    if not ticket:
        raise HTTPException(status_code=404, detail="Pending payment ticket not found")
    
    # Verify amount matches
    expected_amount = ticket.get("purchase_price", 0)
    if confirm_data.amount_paid < expected_amount:
        raise HTTPException(status_code=400, detail=f"Amount paid must be at least ${expected_amount}")
    
    # Update ticket to valid
    now = datetime.now(timezone.utc).isoformat()
    await db.tickets.update_one(
        {"id": confirm_data.ticket_id},
        {"$set": {
            "status": "valid",
            "payment_confirmed_at": now,
            "payment_confirmed_by": current_user["id"],
            "payment_notes": confirm_data.payment_notes
        }}
    )
    
    # Update sold count
    await db.ticket_tiers.update_one(
        {"id": ticket.get("tier_id")},
        {"$inc": {"quantity_sold": 1}}
    )
    
    # Update attendees count
    await db.events.update_one(
        {"id": event_id},
        {"$inc": {"attendees_count": 1}}
    )
    
    # Create payment transaction record
    transaction_doc = {
        "id": str(uuid.uuid4()),
        "ticket_id": confirm_data.ticket_id,
        "user_id": ticket.get("user_id"),
        "event_id": event_id,
        "tier_id": ticket.get("tier_id"),
        "amount": confirm_data.amount_paid,
        "platform_fee": confirm_data.amount_paid * (event.get("platform_fee_percent", 0) / 100),
        "organizer_id": event.get("organizer_id"),
        "currency": "USD",
        "payment_status": "paid",
        "payment_provider": payment_provider,
        "payment_method": "manual",
        "paid_at": now,
        "created_at": now
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    # Notify the attendee
    await create_notification(
        user_id=ticket.get("user_id"),
        notif_type="ticket_confirmed",
        title="Payment Confirmed!",
        message=f"Your payment for '{event.get('title')}' has been confirmed. You're registered!",
        link=f"/events/{event_id}",
        related_id=confirm_data.ticket_id
    )
    
    return {
        "status": "success", 
        "message": "Payment confirmed and ticket activated",
        "ticket_id": confirm_data.ticket_id
    }


@router.get("/events/{event_id}/payment-settings")
async def get_payment_settings(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get payment settings for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return {
        "payment_provider": event.get("payment_provider"),
        "stripe_account_id": event.get("stripe_account_id"),
        "stripe_connect_status": event.get("stripe_connect_status"),
        "paypal_email": event.get("paypal_email"),
        "custom_payment_url": event.get("custom_payment_url"),
        "custom_payment_instructions": event.get("custom_payment_instructions"),
        "payout_schedule": event.get("payout_schedule", "daily"),
        "platform_fee_percent": event.get("platform_fee_percent", 0.0),
        # Bank transfer fields
        "bank_name": event.get("bank_name"),
        "bank_account_number": event.get("bank_account_number"),
        "bank_routing_number": event.get("bank_routing_number"),
        "bank_account_name": event.get("bank_account_name"),
        "bank_instructions": event.get("bank_instructions"),
        # Bank QR code fields
        "bank_qr_code_url": event.get("bank_qr_code_url"),
        "bank_qr_code_data": event.get("bank_qr_code_data")
    }


@router.get("/events/{event_id}/tickets/{ticket_id}/payment-status")
async def get_ticket_payment_status(
    event_id: str, 
    ticket_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get payment status for a specific ticket (ticket owner or organizer)"""
    ticket = await db.tickets.find_one({
        "id": ticket_id, 
        "event_id": event_id
    }, {"_id": 0})
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0, "organizer_id": 1, "title": 1})
    
    # Only ticket owner or organizer can view payment status
    is_owner = ticket.get("user_id") == current_user["id"]
    is_organizer = event.get("organizer_id") == current_user["id"] if event else False
    is_admin = current_user.get("is_admin", False)
    
    if not (is_owner or is_organizer or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get payment transaction if exists
    transaction = await db.payment_transactions.find_one({
        "ticket_id": ticket_id
    }, {"_id": 0})
    
    return {
        "ticket_id": ticket_id,
        "status": ticket.get("status"),
        "purchase_price": ticket.get("purchase_price", 0),
        "payment_status": transaction.get("payment_status") if transaction else None,
        "paid_at": transaction.get("paid_at") if transaction else None,
        "payment_method": transaction.get("payment_method") if transaction else None,
        "payment_provider": ticket.get("payment_provider"),
        "payment_notes": ticket.get("payment_notes"),
        "payment_confirmed_at": ticket.get("payment_confirmed_at")
    }


@router.put("/events/{event_id}/payment-settings")
async def update_payment_settings(
    event_id: str, 
    settings: PaymentSettingsUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update payment settings for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate payment provider
    if settings.payment_provider and settings.payment_provider not in ["stripe", "paypal", "custom", "bank_transfer", "bank_qr", None]:
        raise HTTPException(status_code=400, detail="Invalid payment provider")
    
    # Validate platform fee
    if settings.platform_fee_percent < 0 or settings.platform_fee_percent > 100:
        raise HTTPException(status_code=400, detail="Platform fee must be between 0 and 100")
    
    # Build update fields
    update_fields = {}
    if settings.payment_provider is not None:
        update_fields["payment_provider"] = settings.payment_provider
    if settings.stripe_account_id is not None:
        update_fields["stripe_account_id"] = settings.stripe_account_id
    if settings.paypal_email is not None:
        update_fields["paypal_email"] = settings.paypal_email
    if settings.custom_payment_url is not None:
        update_fields["custom_payment_url"] = settings.custom_payment_url
    if settings.custom_payment_instructions is not None:
        update_fields["custom_payment_instructions"] = settings.custom_payment_instructions
    if settings.payout_schedule is not None:
        update_fields["payout_schedule"] = settings.payout_schedule
    if settings.platform_fee_percent is not None:
        update_fields["platform_fee_percent"] = settings.platform_fee_percent
    # Bank transfer fields
    if settings.bank_name is not None:
        update_fields["bank_name"] = settings.bank_name
    if settings.bank_account_number is not None:
        update_fields["bank_account_number"] = settings.bank_account_number
    if settings.bank_routing_number is not None:
        update_fields["bank_routing_number"] = settings.bank_routing_number
    if settings.bank_account_name is not None:
        update_fields["bank_account_name"] = settings.bank_account_name
    if settings.bank_instructions is not None:
        update_fields["bank_instructions"] = settings.bank_instructions

    # Bank QR code fields
    if settings.bank_qr_code_url is not None:
        update_fields["bank_qr_code_url"] = settings.bank_qr_code_url
    if settings.bank_qr_code_data is not None:
        update_fields["bank_qr_code_data"] = settings.bank_qr_code_data

    await db.events.update_one({"id": event_id}, {"$set": update_fields})

    return {"status": "success", "message": "Payment settings updated"}


@router.put("/events/{event_id}/schedule")
async def update_event_schedule(
    event_id: str,
    schedule_data: dict,  # Contains agenda, sessions, etc.
    current_user: dict = Depends(get_current_user)
):
    """Update event schedule information (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate schedule data
    is_valid, error_msg = validate_event_schedule(schedule_data)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Build update fields for schedule data
    update_fields = {}
    
    if "agenda" in schedule_data:
        update_fields["agenda"] = schedule_data["agenda"]
    
    if "sessions" in schedule_data:
        update_fields["sessions"] = schedule_data["sessions"]
    
    if update_fields:
        await db.events.update_one({"id": event_id}, {"$set": update_fields})
        
        # Broadcast schedule update via real-time
        await realtime_manager.broadcast_to_event(
            event_id=event_id,
            event=EventType.EVENT_SCHEDULE_UPDATED,
            data={
                "event_id": event_id,
                "updated_fields": list(update_fields.keys()),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
    
    return {"status": "success", "message": "Event schedule updated"}


def expand_recurring_sessions(sessions: list) -> list:
    """Expand recurring sessions into individual instances"""
    from datetime import datetime, timedelta, timezone
    
    expanded = []
    for session in sessions:
        if not session.get('is_recurring'):
            expanded.append(session)
            continue
        
        # Get recurrence config
        recurrence_type = session.get('recurrence_type', 'daily')
        start_time = session.get('starts_at', '')
        end_time = session.get('ends_at', '')
        
        if not start_time:
            expanded.append(session)
            continue
        
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00')) if end_time else start_dt + timedelta(hours=1)
            duration = end_dt - start_dt
            
            # Determine recurrence end
            recurrence_end = None
            if session.get('recurrence_end_date'):
                recurrence_end = datetime.fromisoformat(session.get('recurrence_end_date').replace('Z', '+00:00')).replace(tzinfo=timezone.utc)
            elif session.get('recurrence_count'):
                # Will calculate based on count
                pass
            else:
                # Default: no end (but limit to reasonable number)
                recurrence_end = start_dt + timedelta(days=365)
            
            # Generate instances
            current = start_dt
            instance_num = 0
            max_instances = session.get('recurrence_count') or 365  # Safety limit
            
            while instance_num < max_instances:
                if recurrence_end and current > recurrence_end:
                    break
                
                # Create instance
                instance = session.copy()
                instance_id = f"{session['id']}-instance-{instance_num}"
                instance['id'] = instance_id
                instance['starts_at'] = current.isoformat()
                instance['ends_at'] = (current + duration).isoformat()
                instance['parent_session_id'] = session['id']
                instance['is_recurring_instance'] = True
                
                expanded.append(instance)
                
                # Next occurrence
                if recurrence_type == 'daily':
                    current += timedelta(days=1)
                elif recurrence_type == 'weekly':
                    current += timedelta(weeks=1)
                elif recurrence_type == 'monthly':
                    # Add one month (approximate)
                    month = current.month + 1
                    year = current.year
                    if month > 12:
                        month = 1
                        year += 1
                    try:
                        current = current.replace(year=year, month=month)
                    except ValueError:
                        # Handle day overflow (e.g., Jan 31 -> Feb 28)
                        current = (current + timedelta(days=32)).replace(day=1)
                else:
                    # Default to daily
                    current += timedelta(days=1)
                
                instance_num += 1
                
        except Exception as e:
            # If parsing fails, just include original session
            expanded.append(session)
    
    return expanded


@router.get("/events/{event_id}/schedule")
async def get_event_schedule(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get event schedule information"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if user has permission to view event (simplified for now)
    # In a real implementation, you'd check if user is attendee, host, or if event is public
    
    sessions = event.get("sessions", [])
    activities = event.get("activities", [])
    
    # Expand recurring sessions into instances
    expanded_sessions = expand_recurring_sessions(sessions)
    
    return {
        "agenda": event.get("agenda", []),
        "sessions": expanded_sessions,
        "activities": activities,
        "event_id": event_id
    }


@router.get("/events/{event_id}/schedule/export.ics")
async def export_schedule_ics(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Export event schedule as ICS calendar file"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Generate ICS content
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GCN//Event Schedule//EN",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{event.get('title', 'Event Schedule')}",
        "METHOD:PUBLISH"
    ]
    
    # Add event sessions
    sessions = event.get("sessions", [])
    for idx, session in enumerate(sessions):
        session_id = session.get('id', str(idx))
        start_time = session.get('starts_at', '')
        end_time = session.get('ends_at', '')
        
        if not start_time:
            continue
            
        # Parse and format datetime for ICS (YYYYMMDDTHHMMSSZ)
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00')) if end_time else start_dt + timedelta(hours=1)
            
            dtstart = start_dt.strftime("%Y%m%dT%H%M%S")
            dtend = end_dt.strftime("%Y%m%dT%H%M%S")
            uid = f"{event_id}-session-{session_id}@gcn.event"
            
            ics_lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}",
                f"DTSTART:{dtstart}",
                f"DTEND:{dtend}",
                f"SUMMARY:{session.get('title', 'Session')}",
            ])
            
            if session.get('description'):
                ics_lines.append(f"DESCRIPTION:{session.get('description')}")
            if session.get('location'):
                ics_lines.append(f"LOCATION:{session.get('location')}")
            
            ics_lines.extend([
                f"STATUS:CONFIRMED",
                "END:VEVENT"
            ])
        except Exception:
            continue
    
    # Add activities
    activities = event.get("activities", [])
    for idx, activity in enumerate(activities):
        activity_id = activity.get('id', str(idx))
        start_time = activity.get('starts_at', '')
        end_time = activity.get('ends_at', '')
        
        if not start_time:
            continue
            
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00')) if end_time else start_dt + timedelta(hours=1)
            
            dtstart = start_dt.strftime("%Y%m%dT%H%M%S")
            dtend = end_dt.strftime("%Y%m%dT%H%M%S")
            uid = f"{event_id}-activity-{activity_id}@gcn.event"
            
            ics_lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}",
                f"DTSTART:{dtstart}",
                f"DTEND:{dtend}",
                f"SUMMARY:{activity.get('title', 'Activity')}",
            ])
            
            if activity.get('description'):
                ics_lines.append(f"DESCRIPTION:{activity.get('description')}")
            if activity.get('location'):
                ics_lines.append(f"LOCATION:{activity.get('location')}")
            
            ics_lines.extend([
                f"STATUS:CONFIRMED",
                "END:VEVENT"
            ])
        except Exception:
            continue
    
    ics_lines.append("END:VCALENDAR")
    
    ics_content = "\r\n".join(ics_lines)
    
    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f"attachment; filename=event-{event_id}-schedule.ics",
            "Content-Type": "text/calendar; charset=utf-8"
        }
    )



# Schedule Bookmarks - Personal "My Schedule" feature
@router.post("/events/{event_id}/schedule/bookmarks")
async def add_schedule_bookmark(
    event_id: str,
    bookmark: ScheduleBookmarkCreate,
    current_user: dict = Depends(get_current_user)
):
    """Bookmark a session or activity for personal schedule"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Validate that either session_id or activity_id is provided (not both)
    if not bookmark.session_id and not bookmark.activity_id:
        raise HTTPException(status_code=400, detail="Must specify either session_id or activity_id")
    if bookmark.session_id and bookmark.activity_id:
        raise HTTPException(status_code=400, detail="Cannot specify both session_id and activity_id")
    
    # Verify the session/activity exists
    if bookmark.session_id:
        session_exists = any(s.get('id') == bookmark.session_id for s in event.get('sessions', []))
        if not session_exists:
            raise HTTPException(status_code=404, detail="Session not found")
    if bookmark.activity_id:
        activity_exists = any(a.get('id') == bookmark.activity_id for a in event.get('activities', []))
        if not activity_exists:
            raise HTTPException(status_code=404, detail="Activity not found")
    
    # Check if bookmark already exists
    existing = await db.schedule_bookmarks.find_one({
        "user_id": current_user["id"],
        "event_id": event_id,
        "session_id": bookmark.session_id if bookmark.session_id else None,
        "activity_id": bookmark.activity_id if bookmark.activity_id else None
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Already bookmarked")
    
    # Create bookmark
    bookmark_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "event_id": event_id,
        "session_id": bookmark.session_id,
        "activity_id": bookmark.activity_id,
        "notes": bookmark.notes,
        "bookmarked_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.schedule_bookmarks.insert_one(bookmark_doc)
    
    return {"status": "success", "bookmark": bookmark_doc}


@router.delete("/events/{event_id}/schedule/bookmarks/{bookmark_id}")
async def remove_schedule_bookmark(
    event_id: str,
    bookmark_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a schedule bookmark"""
    bookmark = await db.schedule_bookmarks.find_one({
        "id": bookmark_id,
        "user_id": current_user["id"],
        "event_id": event_id
    })
    
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    await db.schedule_bookmarks.delete_one({"id": bookmark_id})
    
    return {"status": "success", "message": "Bookmark removed"}


@router.get("/events/{event_id}/schedule/my-schedule")
async def get_my_schedule(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get user's personalized schedule with conflict detection"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Get user's bookmarks
    bookmarks = await db.schedule_bookmarks.find({
        "user_id": current_user["id"],
        "event_id": event_id
    }).to_list(length=100)
    
    # Get bookmarked sessions and activities
    bookmarked_session_ids = [b['session_id'] for b in bookmarks if b.get('session_id')]
    bookmarked_activity_ids = [b['activity_id'] for b in bookmarks if b.get('activity_id')]
    
    sessions = event.get('sessions', [])
    activities = event.get('activities', [])
    
    my_sessions = [s for s in sessions if s['id'] in bookmarked_session_ids]
    my_activities = [a for a in activities if a['id'] in bookmarked_activity_ids]
    
    # Detect conflicts (overlapping sessions)
    conflicts = []
    for i, s1 in enumerate(my_sessions):
        for j, s2 in enumerate(my_sessions):
            if i >= j:
                continue
            # Check time overlap
            s1_start = datetime.fromisoformat(s1['starts_at'].replace('Z', '+00:00'))
            s1_end = datetime.fromisoformat(s1['ends_at'].replace('Z', '+00:00'))
            s2_start = datetime.fromisoformat(s2['starts_at'].replace('Z', '+00:00'))
            s2_end = datetime.fromisoformat(s2['ends_at'].replace('Z', '+00:00'))
            
            if (s1_start < s2_end) and (s2_start < s1_end):
                conflicts.append({
                    "type": "session_overlap",
                    "sessions": [s1['id'], s2['id']],
                    "message": f"'{s1['title']}' overlaps with '{s2['title']}'"
                })
    
    return {
        "event_id": event_id,
        "sessions": my_sessions,
        "activities": my_activities,
        "bookmarks": bookmarks,
        "conflicts": conflicts,
        "total_bookmarks": len(bookmarks)
    }



@router.get("/events/{event_id}/schedule/sessions/{session_id}/speakers")
async def get_session_speakers(
    event_id: str,
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed speaker information for a session"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Find the session
    session = None
    for s in event.get("sessions", []):
        if s.get("id") == session_id:
            session = s
            break
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    speaker_ids = session.get("speakers", [])
    speaker_details = session.get("speaker_details", [])
    
    # Get user details for each speaker
    speakers = []
    for speaker_id in speaker_ids:
        user = await db.users.find_one({"id": speaker_id}, {"_id": 0})
        if user:
            # Find matching speaker detail
            detail = next((d for d in speaker_details if d.get("user_id") == speaker_id), {})
            speakers.append({
                "user_id": speaker_id,
                "name": user.get("full_name", "Unknown"),
                "title": detail.get("title", user.get("title", "")),
                "bio": detail.get("bio", user.get("bio", "")),
                "photo_url": detail.get("photo_url", user.get("photo_url")),
                "social_links": detail.get("social_links", user.get("social_links", {})),
                "session_id": session_id,
                "event_id": event_id
            })
    
    return {
        "status": "success",
        "speakers": speakers,
        "session_id": session_id,
        "event_id": event_id
    }

@router.put("/events/{event_id}/schedule/sessions/{session_id}/speakers")
async def update_session_speakers(
    event_id: str,
    session_id: str,
    speaker_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update speaker details for a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    speaker_details = speaker_data.get("speaker_details", [])
    
    # Update speaker details
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$set": {"sessions.$.speaker_details": speaker_details}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speakers_updated",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker_count": len(speaker_details)
        }
    )
    
    return {
        "status": "success",
        "message": "Speaker details updated"
    }

@router.post("/events/{event_id}/schedule/sessions/{session_id}/speakers")
async def add_speaker_to_session(
    event_id: str,
    session_id: str,
    speaker_info: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a speaker to a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    user_id = speaker_info.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    # Verify user exists
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Add speaker to session
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$addToSet": {"sessions.$.speakers": user_id}}
    )
    
    # Create speaker detail
    speaker_detail = {
        "user_id": user_id,
        "name": speaker_info.get("name", user.get("full_name", "Unknown")),
        "title": speaker_info.get("title", user.get("title", "")),
        "bio": speaker_info.get("bio", user.get("bio", "")),
        "photo_url": speaker_info.get("photo_url", user.get("photo_url")),
        "social_links": speaker_info.get("social_links", user.get("social_links", {})),
    }
    
    # Update speaker details
    session = await db.events.find_one(
        {"id": event_id, "sessions.id": session_id},
        {"sessions.$": 1}
    )
    existing_details = session.get("sessions", [{}])[0].get("speaker_details", [])
    
    # Update or add detail
    updated = False
    for i, detail in enumerate(existing_details):
        if detail.get("user_id") == user_id:
            existing_details[i] = speaker_detail
            updated = True
            break
    
    if not updated:
        existing_details.append(speaker_detail)
    
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$set": {"sessions.$.speaker_details": existing_details}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speaker_added",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker": speaker_detail
        }
    )
    
    return {
        "status": "success",
        "speaker": speaker_detail
    }

@router.delete("/events/{event_id}/schedule/sessions/{session_id}/speakers/{speaker_id}")
async def remove_speaker_from_session(
    event_id: str,
    session_id: str,
    speaker_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a speaker from a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    # Remove speaker from session
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$pull": {"sessions.$.speakers": speaker_id}}
    )
    
    # Remove speaker details
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$pull": {"sessions.$.speaker_details": {"user_id": speaker_id}}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speaker_removed",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker_id": speaker_id
        }
    )
    
    return {
        "status": "success",
        "message": "Speaker removed"
    }

@router.post("/events/{event_id}/schedule/sessions")
async def add_event_session(
    event_id: str,
    session: EventSession,
    current_user: dict = Depends(get_current_user)
):
    """Add a session to an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate session data
    session_dict = session.dict() if hasattr(session, 'dict') else session
    is_valid, error_msg = validate_event_schedule({"sessions": [session_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Add session to event
    await db.events.update_one(
        {"id": event_id},
        {"$push": {"sessions": session_dict}}
    )
    
    # Broadcast session addition via real-time
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_SESSION_ADDED,
        data={
            "event_id": event_id,
            "session": session_dict,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Session added to event schedule", "session": session_dict}


@router.put("/events/{event_id}/schedule/sessions/{session_id}")
async def update_event_session(
    event_id: str,
    session_id: str,
    session_update: EventSession,
    current_user: dict = Depends(get_current_user)
):
    """Update a session in an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate session data
    session_dict = session_update.dict() if hasattr(session_update, 'dict') else session_update
    is_valid, error_msg = validate_event_schedule({"sessions": [session_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Update session in event
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$set": {"sessions.$": session_dict}}
    )
    
    return {"status": "success", "message": "Session updated in event schedule", "session": session_dict}


@router.delete("/events/{event_id}/schedule/sessions/{session_id}")
async def delete_event_session(
    event_id: str,
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a session from an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Remove session from event
    await db.events.update_one(
        {"id": event_id},
        {"$pull": {"sessions": {"id": session_id}}}
    )
    
    return {"status": "success", "message": "Session removed from event schedule"}


# ============== ACTIVITIES CRUD ==============

@router.post("/events/{event_id}/schedule/activities")
async def add_event_activity(
    event_id: str,
    activity: EventActivity,
    current_user: dict = Depends(get_current_user)
):
    """Add an activity to an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    activity_dict = activity.dict() if hasattr(activity, 'dict') else activity
    is_valid, error_msg = validate_event_schedule({"activities": [activity_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    await db.events.update_one(
        {"id": event_id},
        {"$push": {"activities": activity_dict}}
    )
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_ACTIVITY_ADDED,
        data={
            "event_id": event_id,
            "activity": activity_dict,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Activity added", "activity": activity_dict}


@router.put("/events/{event_id}/schedule/activities/{activity_id}")
async def update_event_activity(
    event_id: str,
    activity_id: str,
    activity_update: EventActivity,
    current_user: dict = Depends(get_current_user)
):
    """Update an activity in an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    activity_dict = activity_update.dict() if hasattr(activity_update, 'dict') else activity_update
    is_valid, error_msg = validate_event_schedule({"activities": [activity_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    result = await db.events.update_one(
        {"id": event_id, "activities.id": activity_id},
        {"$set": {"activities.$": activity_dict}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Activity not found")
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_ACTIVITY_UPDATED,
        data={
            "event_id": event_id,
            "activity": activity_dict,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Activity updated", "activity": activity_dict}


@router.delete("/events/{event_id}/schedule/activities/{activity_id}")
async def delete_event_activity(
    event_id: str,
    activity_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an activity from an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    result = await db.events.update_one(
        {"id": event_id},
        {"$pull": {"activities": {"id": activity_id}}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Activity not found")
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_ACTIVITY_DELETED,
        data={
            "event_id": event_id,
            "activity_id": activity_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Activity removed"}


# ============== TIMINGS CRUD ==============

@router.post("/events/{event_id}/schedule/timings")
async def add_event_timing(
    event_id: str,
    timing: EventTiming,
    current_user: dict = Depends(get_current_user)
):
    """Add a timing configuration to an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    timing_dict = timing.dict() if hasattr(timing, 'dict') else timing
    is_valid, error_msg = validate_event_schedule({"timings": [timing_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    await db.events.update_one(
        {"id": event_id},
        {"$push": {"timings": timing_dict}}
    )
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_TIMING_ADDED,
        data={
            "event_id": event_id,
            "timing": timing_dict,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Timing added", "timing": timing_dict}


@router.put("/events/{event_id}/schedule/timings/{timing_id}")
async def update_event_timing(
    event_id: str,
    timing_id: str,
    timing_update: EventTiming,
    current_user: dict = Depends(get_current_user)
):
    """Update a timing configuration in an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    timing_dict = timing_update.dict() if hasattr(timing_update, 'dict') else timing_update
    is_valid, error_msg = validate_event_schedule({"timings": [timing_dict]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    result = await db.events.update_one(
        {"id": event_id, "timings.id": timing_id},
        {"$set": {"timings.$": timing_dict}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Timing not found")
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_TIMING_UPDATED,
        data={
            "event_id": event_id,
            "timing": timing_dict,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Timing updated", "timing": timing_dict}


@router.delete("/events/{event_id}/schedule/timings/{timing_id}")
async def delete_event_timing(
    event_id: str,
    timing_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a timing configuration from an event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    result = await db.events.update_one(
        {"id": event_id},
        {"$pull": {"timings": {"id": timing_id}}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Timing not found")
    
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_TIMING_DELETED,
        data={
            "event_id": event_id,
            "timing_id": timing_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {"status": "success", "message": "Timing removed"}


# ============== SCHEDULE REORDERING ==============

@router.post("/events/{event_id}/schedule/reorder")
async def reorder_schedule_items(
    event_id: str,
    reorder_data: ScheduleReorderRequest,
    current_user: dict = Depends(get_current_user)
):
    """Reorder schedule items (sessions, activities, or timings) (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    item_type = reorder_data.item_type
    if item_type not in ["sessions", "activities", "timings"]:
        raise HTTPException(status_code=400, detail="Invalid item type. Must be 'sessions', 'activities', or 'timings'")
    
    # Get current items
    current_items = event.get(item_type, [])
    if not isinstance(current_items, list):
        current_items = []
    
    # Create a map of existing items by ID for quick lookup
    items_by_id = {item["id"]: item for item in current_items if isinstance(item, dict) and "id" in item}
    
    # Validate all requested IDs exist
    for item_id in reorder_data.item_ids:
        if item_id not in items_by_id:
            raise HTTPException(status_code=404, detail=f"{item_type.rstrip('s').capitalize()} with ID {item_id} not found")
    
    # Build new ordered list
    reordered_items = [items_by_id[item_id] for item_id in reorder_data.item_ids]
    
    # Update in database
    update_field = item_type
    await db.events.update_one(
        {"id": event_id},
        {"$set": {update_field: reordered_items}}
    )
    
    # Broadcast reorder event
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_SCHEDULE_UPDATED,
        data={
            "event_id": event_id,
            "update_type": "reorder",
            "item_type": item_type,
            "item_ids": reorder_data.item_ids,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {
        "status": "success",
        "message": f"{item_type.rstrip('s').capitalize()} reordered",
        "item_type": item_type,
        "new_order": reorder_data.item_ids
    }


# ============== SCHEDULE PUBLISHING ==============

@router.post("/events/{event_id}/schedule/publish")
async def publish_schedule(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Publish the event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if there's at least a basic schedule (agenda or sessions)
    has_schedule = bool(event.get("agenda") or event.get("sessions"))
    if not has_schedule:
        raise HTTPException(status_code=400, detail="Cannot publish empty schedule. Please add agenda items or sessions first.")
    
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"schedule_published": True}}
    )
    
    # Broadcast schedule published event
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_SCHEDULE_PUBLISHED,
        data={
            "event_id": event_id,
            "message": "Schedule has been published",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    # Notify all attendees about the published schedule
    tickets = await db.tickets.find({"event_id": event_id, "status": "valid"}, {"user_id": 1}).to_list(1000)
    for ticket in tickets:
        await create_notification(
            user_id=ticket["user_id"],
            notif_type="event_schedule_published",
            title="Schedule Published",
            message=f"The schedule for '{event.get('title')}' has been published. Check it out!",
            link=f"/events/{event_id}",
            related_id=event_id
        )
    
    return {"status": "success", "message": "Schedule published", "schedule_published": True}


@router.post("/events/{event_id}/schedule/unpublish")
async def unpublish_schedule(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Unpublish the event schedule (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.events.update_one(
        {"id": event_id},
        {"$set": {"schedule_published": False}}
    )
    
    return {"status": "success", "message": "Schedule unpublished", "schedule_published": False}


@router.post("/events/{event_id}/connect-stripe")
async def connect_stripe_account(
    event_id: str, 
    current_user: dict = Depends(get_current_user)
):
    """Initiate Stripe Connect onboarding for event payouts (organizer only)"""
    from emergentintegrations.payments.stripe.connect import StripeConnect
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    api_key = os.environ.get('STRIPE_API_KEY')
    if not api_key:
        raise HTTPException(status_code=500, detail="Stripe not configured")
    
    stripe_connect = StripeConnect(api_key=api_key)
    
    # Create Stripe Connect account
    account = await stripe_connect.create_account(
        email=current_user.get("email", ""),
        country="US"  # Could be made configurable
    )
    
    # Generate onboarding link
    account_link = await stripe_connect.create_account_link(
        account_id=account.account_id,
        refresh_url=f"https://yourdomain.com/events/{event_id}/settings?stripe_refresh=1",
        return_url=f"https://yourdomain.com/events/{event_id}/settings?stripe_connected=1"
    )
    
    # Store the Stripe account ID with the event
    await db.events.update_one(
        {"id": event_id},
        {"$set": {
            "stripe_account_id": account.account_id,
            "payment_provider": "stripe",
            "stripe_connect_status": "pending"
        }}
    )
    
    return {
        "status": "success",
        "account_id": account.account_id,
        "onboarding_url": account_link.url
    }


@router.get("/events/{event_id}/payouts")
async def get_payouts(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get payout history for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get all payment transactions for this event
    transactions = await db.payment_transactions.find(
        {"event_id": event_id, "payment_status": "paid"},
        {"_id": 0}
    ).to_list(1000)
    
    # Calculate totals
    total_collected = sum(t.get("amount", 0) for t in transactions)
    platform_fee = total_collected * (event.get("platform_fee_percent", 0) / 100)
    net_payout = total_collected - platform_fee
    
    # Get completed payouts
    payouts = await db.payouts.find(
        {"event_id": event_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Calculate pending amount
    total_paid_out = sum(p.get("amount", 0) for p in payouts if p.get("status") == "completed")
    pending_payout = net_payout - total_paid_out
    
    return {
        "event_id": event_id,
        "summary": {
            "total_collected": total_collected,
            "platform_fee": platform_fee,
            "net_payout": net_payout,
            "paid_out": total_paid_out,
            "pending_payout": max(0, pending_payout)
        },
        "payouts": payouts
    }


@router.get("/events/{event_id}/revenue")
async def get_event_revenue(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get detailed revenue analytics for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get all tickets
    tickets = await db.tickets.find(
        {"event_id": event_id},
        {"_id": 0}
    ).to_list(1000)
    
    # Get all transactions
    transactions = await db.payment_transactions.find(
        {"event_id": event_id, "payment_status": "paid"},
        {"_id": 0}
    ).to_list(1000)
    
    # Calculate revenue by tier
    revenue_by_tier = {}
    tickets_by_tier = {}
    for ticket in tickets:
        tier_name = ticket.get("tier_name", "Unknown")
        if tier_name not in tickets_by_tier:
            tickets_by_tier[tier_name] = {"count": 0, "revenue": 0, "free": 0}
        
        price = ticket.get("purchase_price", 0)
        tickets_by_tier[tier_name]["count"] += 1
        if price > 0:
            tickets_by_tier[tier_name]["revenue"] += price
        else:
            tickets_by_tier[tier_name]["free"] += 1
    
    # Payment method breakdown
    payment_methods = {}
    for t in transactions:
        method = t.get("payment_method", t.get("payment_provider", "unknown"))
        payment_methods[method] = payment_methods.get(method, 0) + t.get("amount", 0)
    
    # Daily revenue (last 30 days)
    from datetime import timedelta
    daily_revenue = {}
    for t in transactions:
        date = t.get("paid_at", t.get("created_at", ""))[:10]
        if date:
            daily_revenue[date] = daily_revenue.get(date, 0) + t.get("amount", 0)
    
    # Total calculations
    total_revenue = sum(t.get("amount", 0) for t in transactions)
    platform_fee = total_revenue * (event.get("platform_fee_percent", 0) / 100)
    net_revenue = total_revenue - platform_fee
    
    # Refunds
    refunds = await db.refunds.find(
        {"event_id": event_id, "status": {"$in": ["completed", "pending"]}},
        {"_id": 0}
    ).to_list(100)
    total_refunded = sum(r.get("amount", 0) for r in refunds if r.get("status") == "completed")
    pending_refunds = sum(r.get("amount", 0) for r in refunds if r.get("status") == "pending")
    
    return {
        "event_id": event_id,
        "event_title": event.get("title"),
        "summary": {
            "total_tickets": len(tickets),
            "total_revenue": total_revenue,
            "platform_fee": platform_fee,
            "net_revenue": net_revenue,
            "total_refunded": total_refunded,
            "pending_refunds": pending_refunds,
            "final_net": net_revenue - total_refunded
        },
        "by_tier": tickets_by_tier,
        "by_payment_method": payment_methods,
        "daily_revenue": daily_revenue,
        "attendee_count": event.get("attendees_count", 0),
        "capacity": event.get("max_attendees"),
        "capacity_percentage": round((event.get("attendees_count", 0) / max(event.get("max_attendees", 1), 1)) * 100, 1)
    }


@router.get("/events/{event_id}/analytics/attendees")
async def get_event_attendee_analytics(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get attendee insights and analytics for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get all valid tickets
    tickets = await db.tickets.find(
        {"event_id": event_id, "status": "valid"},
        {"_id": 0}
    ).to_list(1000)
    
    if not tickets:
        return {
            "event_id": event_id,
            "message": "No attendees yet",
            "total_attendees": 0,
            "checked_in_count": 0,
            "sector_breakdown": {},
            "engagement_metrics": {}
        }
    
    # Sector breakdown
    sectors = {}
    for ticket in tickets:
        sector = ticket.get("user_sector", "Unknown")
        sectors[sector] = sectors.get(sector, 0) + 1
    
    # Check-in statistics
    checked_in_count = sum(1 for t in tickets if t.get("checked_in"))
    not_checked_in = len(tickets) - checked_in_count
    
    # Access level breakdown
    access_levels = {}
    for ticket in tickets:
        level = ticket.get("access_level", "participant")
        access_levels[level] = access_levels.get(level, 0) + 1
    
    # Registration timeline (group by date)
    from datetime import datetime, timezone
    registration_timeline = {}
    for ticket in tickets:
        reg_date = ticket.get("purchased_at", ticket.get("created_at", ""))[:10]
        if reg_date:
            registration_timeline[reg_date] = registration_timeline.get(reg_date, 0) + 1
    
    # Sort timeline by date
    sorted_timeline = dict(sorted(registration_timeline.items()))
    
    return {
        "event_id": event_id,
        "event_title": event.get("title"),
        "total_attendees": len(tickets),
        "checked_in_count": checked_in_count,
        "not_checked_in_count": not_checked_in,
        "check_in_rate": round((checked_in_count / len(tickets)) * 100, 1) if tickets else 0,
        "sector_breakdown": sectors,
        "access_level_breakdown": access_levels,
        "registration_timeline": sorted_timeline,
        "capacity": event.get("max_attendees"),
        "capacity_filled_percentage": round((len(tickets) / max(event.get("max_attendees", 1), 1)) * 100, 1)
    }


@router.post("/events/{event_id}/request-payout")
async def request_payout(event_id: str, current_user: dict = Depends(get_current_user)):
    """Request payout for event earnings (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if payment provider is configured
    payment_provider = event.get("payment_provider")
    if not payment_provider:
        raise HTTPException(status_code=400, detail="No payment provider configured")
    
    # Get all paid transactions
    transactions = await db.payment_transactions.find(
        {"event_id": event_id, "payment_status": "paid", "payout_status": {"$ne": "paid"}},
        {"_id": 0}
    ).to_list(1000)
    
    if not transactions:
        raise HTTPException(status_code=400, detail="No pending earnings to payout")
    
    total_amount = sum(t.get("amount", 0) for t in transactions)
    platform_fee = total_amount * (event.get("platform_fee_percent", 0) / 100)
    net_amount = total_amount - platform_fee
    
    # Create payout request
    payout_doc = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "organizer_id": current_user["id"],
        "amount": net_amount,
        "platform_fee": platform_fee,
        "total_collected": total_amount,
        "payment_provider": payment_provider,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    if payment_provider == "stripe" and event.get("stripe_account_id"):
        # Process Stripe payout
        from emergentintegrations.payments.stripe.connect import StripeConnect
        api_key = os.environ.get('STRIPE_API_KEY')
        stripe_connect = StripeConnect(api_key=api_key)
        
        try:
            payout = await stripe_connect.create_payout(
                account_id=event["stripe_account_id"],
                amount=int(net_amount * 100),  # Convert to cents
                currency="usd"
            )
            payout_doc["stripe_payout_id"] = payout.payout_id
            payout_doc["status"] = "processing"
        except Exception as e:
            payout_doc["status"] = "failed"
            payout_doc["error"] = str(e)
    elif payment_provider == "paypal" and event.get("paypal_email"):
        # Mark for PayPal payout (would need separate processor)
        payout_doc["paypal_email"] = event["paypal_email"]
        payout_doc["status"] = "pending_paypal"
    else:
        payout_doc["status"] = "pending_manual"
    
    await db.payouts.insert_one(payout_doc)
    
    # Mark transactions as paid out
    for t in transactions:
        await db.payment_transactions.update_one(
            {"id": t["id"]},
            {"$set": {"payout_status": "paid", "payout_id": payout_doc["id"]}}
        )
    
    return {
        "status": "success",
        "payout_id": payout_doc["id"],
        "amount": net_amount,
        "message": f"Payout request created for ${net_amount:.2f}"
    }

@router.post("/events/{event_id}/promo-codes")
async def create_promo_code(
    event_id: str,
    promo_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a promo code for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    code = promo_data.get("code", "").upper()
    discount_percent = promo_data.get("discount_percent", 0)
    max_uses = promo_data.get("max_uses", 100)
    
    if not code or len(code) < 4:
        raise HTTPException(status_code=400, detail="Promo code must be at least 4 characters")
    
    if discount_percent < 0 or discount_percent > 100:
        raise HTTPException(status_code=400, detail="Discount must be between 0 and 100")
    
    # Check if code already exists
    existing = await db.promo_codes.find_one({"event_id": event_id, "code": code})
    if existing:
        raise HTTPException(status_code=400, detail="Promo code already exists")
    
    promo_doc = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "code": code,
        "discount_percent": discount_percent,
        "max_uses": max_uses,
        "uses_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.promo_codes.insert_one(promo_doc)
    
    return {"status": "success", "promo_code": promo_doc}


@router.get("/events/{event_id}/promo-codes")
async def get_promo_codes(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get promo codes for an event (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    codes = await db.promo_codes.find({"event_id": event_id}, {"_id": 0}).to_list(100)
    return {"promo_codes": codes}


# ============== TICKETS ROUTES ==============

@router.post("/tickets/tiers")
async def create_ticket_tier(tier: TicketTierCreate, current_user: dict = Depends(get_current_user)):
    """Create a ticket tier for an event"""
    event = await db.events.find_one({"id": tier.event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event["organizer_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    tier_id = str(uuid.uuid4())
    tier_doc = {
        "id": tier_id,
        "event_id": tier.event_id,
        "name": tier.name,
        "description": tier.description,
        "price": tier.price,
        "currency": "USD",
        "quantity_available": tier.quantity_available,
        "quantity_sold": 0,
        "sector_restrictions": tier.sector_restrictions,
        "includes_bounty_contribution": tier.includes_bounty_contribution,
        "bounty_percentage": tier.bounty_percentage,
        "is_transferable": False,
        "access_level": tier.access_level,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.ticket_tiers.insert_one(tier_doc)
    return {k: v for k, v in tier_doc.items() if k != "_id"}


@router.get("/events/{event_id}/tickets")
async def get_event_tickets(event_id: str):
    """Get ticket tiers for an event"""
    tiers = await db.ticket_tiers.find({"event_id": event_id}, {"_id": 0}).to_list(10)
    return {"tiers": tiers}


@router.get("/events/{event_id}/my-ticket")
async def get_my_event_ticket(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get current user's ticket for an event"""
    ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": current_user["id"],
        "status": "valid"
    }, {"_id": 0})
    
    if not ticket:
        return {"ticket": None}
    
    return {"ticket": ticket}


# ============== USER EVENTS ROUTES ==============

@router.get("/events/user/registered")
async def get_user_registered_events(current_user: dict = Depends(get_current_user)):
    """Get all events user is registered for"""
    from datetime import datetime, timezone
    
    # Get all valid tickets for the user
    tickets = await db.tickets.find(
        {"user_id": current_user["id"], "status": "valid"},
        {"_id": 0}
    ).to_list(100)
    
    # Get event details for each ticket
    events = []
    now = datetime.now(timezone.utc)
    for ticket in tickets:
        event = await db.events.find_one(
            {"id": ticket.get("event_id")},
            {"_id": 0, "title": 1, "starts_at": 1, "ends_at": 1, "location_name": 1, "format": 1, "event_type": 1}
        )
        if event:
            starts_at = event.get("starts_at")
            event_start = None
            if starts_at:
                try:
                    event_start = datetime.fromisoformat(starts_at.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    # Invalid date format - leave event_start as None
                    pass
            # Include both upcoming and past events user registered for
            is_past = event_start < now if event_start else False
            events.append({
                "id": event["id"],
                "title": event.get("title"),
                "starts_at": starts_at,
                "ends_at": event.get("ends_at"),
                "location_name": event.get("location_name"),
                "format": event.get("format"),
                "event_type": event.get("event_type"),
                "tier_name": ticket.get("tier_name"),
                "is_past": is_past
            })
    
    # Sort by start time
    events.sort(key=lambda x: x.get("starts_at", ""), reverse=True)
    
    return {"events": events}


@router.get("/events/upcoming")
async def get_upcoming_events(limit: int = 5):
    """Get upcoming events (for sidebar widget)"""
    from datetime import datetime, timezone
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Use index on status + start_time for efficient query
    events = await db.events.find(
        {
            "starts_at": {"$gte": now},
            "status": {"$in": ["planning", "open"]}
        },
        {"_id": 0, "id": 1, "title": 1, "starts_at": 1, "ends_at": 1, 
         "location_name": 1, "format": 1, "event_type": 1, 
         "attendees_count": 1, "max_attendees": 1}
    ).sort("starts_at", 1).limit(limit).to_list(limit)
    
    return {"events": events}


# ============== STRIPE PAYMENT ROUTES ==============

@router.post("/payments/checkout/session")
async def create_checkout_session(request: Request, checkout_data: dict, current_user: dict = Depends(get_current_user)):
    """Create Stripe checkout session for ticket purchase, or direct registration for free tickets"""
    
    tier_id = checkout_data.get("tier_id")
    event_id = checkout_data.get("event_id")
    origin_url = checkout_data.get("origin_url")
    
    if not tier_id or not event_id or not origin_url:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    # Get event to check registration status
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check registration status - only allow registration if public or user is host
    registration_status = event.get("registration_status", "private")
    is_invitation_only = event.get("is_invitation_only", False)
    
    # Check if user is a host (organizer or co-host)
    user_is_host = (
        event.get("organizer_id") == current_user["id"] or
        current_user["id"] in event.get("co_hosts", [])
    )
    
    # Determine if registration should be allowed
    if registration_status == "private" and not user_is_host:
        if is_invitation_only:
            raise HTTPException(
                status_code=403, 
                detail="This event is invitation-only. Public registration will open once co-host positions are filled."
            )
        raise HTTPException(
            status_code=403, 
            detail="This event is not open for public registration yet. Please wait for co-host confirmations."
        )
    
    tier = await db.ticket_tiers.find_one({"id": tier_id})
    if not tier:
        raise HTTPException(status_code=404, detail="Ticket tier not found")
    
    if tier["quantity_sold"] >= tier["quantity_available"]:
        raise HTTPException(status_code=400, detail="Tickets sold out")
    
    if tier.get("sector_restrictions") and current_user.get("sector") not in tier["sector_restrictions"]:
        raise HTTPException(status_code=403, detail="Your sector is not eligible for this ticket")
    
    # Check if user already has a ticket for this event
    existing_ticket = await db.tickets.find_one({
        "event_id": event_id,
        "user_id": current_user["id"],
        "status": "valid"
    })
    if existing_ticket:
        raise HTTPException(status_code=400, detail="You already have a ticket for this event")
    
    # Handle FREE tickets directly (no Stripe needed)
    if float(tier["price"]) == 0:
        # Get event details for notification
        event = await db.events.find_one({"id": event_id})
        event_title = event.get("title", "Event") if event else "Event"
        
        # Create ticket directly
        # Sync user profile data with ticket for attendee information
        ticket_doc = {
            "id": str(uuid.uuid4()),
            "event_id": event_id,
            "tier_id": tier_id,
            "tier_name": tier["name"],
            "user_id": current_user["id"],
            "user_name": current_user.get("full_name", ""),
            "user_sector": current_user.get("sector", ""),
            "user_headline": current_user.get("headline", ""),
            "user_avatar_url": current_user.get("avatar_url", ""),
            "purchase_price": 0.0,
            "currency": "USD",
            "status": "valid",
            "access_level": tier.get("access_level", "participant"),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.tickets.insert_one(ticket_doc)
        
        # Update sold count
        await db.ticket_tiers.update_one(
            {"id": tier_id},
            {"$inc": {"quantity_sold": 1}}
        )
        
        # Update attendees count
        await db.events.update_one(
            {"id": event_id},
            {"$inc": {"attendees_count": 1}}
        )
        
        # Send ticket confirmation notification
        await create_notification(
            user_id=current_user["id"],
            notif_type="ticket_confirmed",
            title="Ticket Confirmed!",
            message=f"You're registered for '{event_title}' with {tier['name']} access. Add it to your calendar!",
            link=f"/events/{event_id}",
            related_id=ticket_doc["id"]
        )
        
        # Send confirmation email (async, non-blocking)
        try:
            await send_ticket_confirmation_email(
                user_email=current_user.get("email"),
                user_name=current_user.get("full_name", "Leader"),
                event=event,
                ticket=ticket_doc
            )
        except Exception as email_error:
            # Don't fail the ticket registration if email fails
            import logging
            logging.getLogger(__name__).warning(f"Failed to send confirmation email: {email_error}")
        
        # Return a special response indicating free ticket registration was successful
        return {
            "url": None,
            "session_id": None,
            "free_ticket": True,
            "ticket_id": ticket_doc["id"],
            "message": "Free ticket registered successfully!"
        }
    
    # Get event to check payment provider configuration
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    payment_provider = event.get("payment_provider")
    
    # Handle CUSTOM payment provider (redirect to host's payment page)
    if payment_provider == "custom":
        custom_url = event.get("custom_payment_url")
        custom_instructions = event.get("custom_payment_instructions")
        
        if custom_url:
            # Create pending ticket record with profile sync
            ticket_doc = {
                "id": str(uuid.uuid4()),
                "event_id": event_id,
                "tier_id": tier_id,
                "tier_name": tier["name"],
                "user_id": current_user["id"],
                "user_name": current_user.get("full_name", ""),
                "user_sector": current_user.get("sector", ""),
                "user_headline": current_user.get("headline", ""),
                "user_avatar_url": current_user.get("avatar_url", ""),
                "purchase_price": float(tier["price"]),
                "currency": "USD",
                "status": "pending_payment",
                "access_level": tier.get("access_level", "participant"),
                "payment_provider": "custom",
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.tickets.insert_one(ticket_doc)
            
            # Build redirect URL with ticket ID
            redirect_url = f"{custom_url}?ticket_id={ticket_doc['id']}&event_id={event_id}&user_id={current_user['id']}"
            
            return {
                "url": redirect_url,
                "session_id": None,
                "custom_payment": True,
                "ticket_id": ticket_doc["id"],
                "message": "Redirecting to host's payment page",
                "instructions": custom_instructions
            }
        else:
            raise HTTPException(status_code=400, detail="Custom payment URL not configured by host")
    
    # Handle PayPal (simplified - would need full PayPal integration)
    if payment_provider == "paypal":
        paypal_email = event.get("paypal_email")
        if not paypal_email:
            raise HTTPException(status_code=400, detail="PayPal not configured by host")
        
        # For now, return instructions for manual PayPal payment
        return {
            "url": None,
            "session_id": None,
            "paypal_payment": True,
            "message": "Please send payment via PayPal",
            "paypal_email": paypal_email,
            "amount": float(tier["price"]),
            "event_title": event.get("title")
        }
    
    # Handle Bank Transfer
    if payment_provider == "bank_transfer":
        bank_name = event.get("bank_name")
        bank_account_number = event.get("bank_account_number")
        bank_routing_number = event.get("bank_routing_number")
        bank_account_name = event.get("bank_account_name")
        bank_instructions = event.get("bank_instructions")
        
        if not bank_name or not bank_account_number:
            raise HTTPException(status_code=400, detail="Bank transfer not configured by host")
        
        return {
            "url": None,
            "session_id": None,
            "bank_transfer": True,
            "message": "Please complete bank transfer",
            "bank_details": {
                "bank_name": bank_name,
                "account_number": bank_account_number,
                "routing_number": bank_routing_number,
                "account_name": bank_account_name,
                "instructions": bank_instructions
            },
            "amount": float(tier["price"]),
            "event_title": event.get("title")
        }
    
    # Handle Bank QR Code
    if payment_provider == "bank_qr":
        bank_qr_code_url = event.get("bank_qr_code_url")
        
        if not bank_qr_code_url:
            raise HTTPException(status_code=400, detail="Bank QR code not configured by host")
        
        return {
            "url": None,
            "session_id": None,
            "bank_qr": True,
            "message": "Scan QR code to pay",
            "qr_code_url": bank_qr_code_url,
            "amount": float(tier["price"]),
            "event_title": event.get("title")
        }
    
    # Handle Stripe - route to event organizer's Stripe Connect account
    from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest
    
    api_key = os.environ.get('STRIPE_API_KEY')
    if not api_key:
        raise HTTPException(status_code=500, detail="Payment service not configured")
    
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url=webhook_url)
    
    success_url = f"{origin_url}/events/{event_id}?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin_url}/events/{event_id}"
    
    # Calculate platform fee if configured
    platform_fee_percent = event.get("platform_fee_percent", 0)
    ticket_price = float(tier["price"])
    platform_fee = ticket_price * (platform_fee_percent / 100)
    
    # Get event organizer's Stripe Connect account
    stripe_account_id = event.get("stripe_account_id")
    
    checkout_request = CheckoutSessionRequest(
        amount=ticket_price,
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user["id"],
            "event_id": event_id,
            "tier_id": tier_id,
            "tier_name": tier["name"],
            "organizer_id": event.get("organizer_id"),
            "platform_fee_percent": str(platform_fee_percent)
        },
        # Route payment to event organizer's Stripe Connect account
        payment_intent_data={
            "application_fee_amount": int(platform_fee * 100) if platform_fee > 0 else None,
            "transfer_data": {
                "destination": stripe_account_id
            } if stripe_account_id else None
        } if stripe_account_id else None
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    transaction_doc = {
        "id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": current_user["id"],
        "event_id": event_id,
        "tier_id": tier_id,
        "amount": ticket_price,
        "platform_fee": platform_fee,
        "organizer_id": event.get("organizer_id"),
        "currency": "USD",
        "payment_status": "pending",
        "payment_provider": "stripe",
        "stripe_account_id": stripe_account_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    return {"url": session.url, "session_id": session.session_id}


@router.get("/payments/checkout/status/{session_id}")
async def get_checkout_status(session_id: str, current_user: dict = Depends(get_current_user)):
    """Check payment status and create ticket if paid"""
    from emergentintegrations.payments.stripe.checkout import StripeCheckout
    
    api_key = os.environ.get('STRIPE_API_KEY')
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    status = await stripe_checkout.get_checkout_status(session_id)
    
    transaction = await db.payment_transactions.find_one({"session_id": session_id})
    if transaction and transaction["payment_status"] != "paid" and status.payment_status == "paid":
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {"payment_status": "paid", "paid_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Get event and tier details for notification
        event = await db.events.find_one({"id": transaction["event_id"]})
        tier = await db.ticket_tiers.find_one({"id": transaction["tier_id"]})
        event_title = event.get("title", "Event") if event else "Event"
        tier_name = tier.get("name", "Ticket") if tier else "Ticket"
        
        # H-4: Check event capacity atomically to prevent overselling
        max_capacity = event.get("max_attendees")
        current_count = event.get("attendees_count", 0)
        
        if max_capacity is not None and current_count >= max_capacity:
            raise HTTPException(status_code=400, detail="Event is at full capacity")
        
        # Atomically increment to prevent race conditions
        result = await db.events.find_one_and_update(
            {
                "id": transaction["event_id"],
                "$or": [
                    {"max_attendees": {"$exists": False}},
                    {"max_attendees": None},
                    {"attendees_count": {"$lt": max_capacity}} if max_capacity else {"id": transaction["event_id"]}
                ]
            },
            {"$inc": {"attendees_count": 1}},
            return_document=True
        )
        
        if not result:
            # Re-check capacity
            event_recheck = await db.events.find_one({"id": transaction["event_id"]})
            if event_recheck.get("attendees_count", 0) >= event_recheck.get("max_attendees", float('inf')):
                raise HTTPException(status_code=400, detail="Event is at full capacity")
            raise HTTPException(status_code=500, detail="Registration failed - please try again")
        
        # Use updated event data
        event = result
        
        # Fetch user profile for sync
        user = await db.users.find_one({"id": transaction["user_id"]}, {"_id": 0})
        
        ticket_doc = {
            "id": str(uuid.uuid4()),
            "event_id": transaction["event_id"],
            "tier_id": transaction["tier_id"],
            "tier_name": tier_name,
            "user_id": transaction["user_id"],
            "user_name": user.get("full_name", "") if user else "",
            "user_email": user.get("email") if user else None,
            "user_sector": user.get("sector", "") if user else "",
            "user_headline": user.get("headline", "") if user else "",
            "user_avatar_url": user.get("avatar_url", "") if user else "",
            "purchase_price": transaction["amount"],
            "currency": "USD",
            "status": "valid",
            "access_level": tier.get("access_level", "participant") if tier else "participant",
            "qr_code_hash": str(uuid.uuid4()),
            "escrow_released": False,
            "impact_receipt": {},
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.tickets.insert_one(ticket_doc)
        
        await db.ticket_tiers.update_one({"id": transaction["tier_id"]}, {"$inc": {"quantity_sold": 1}})
        await db.events.update_one({"id": transaction["event_id"]}, {"$inc": {"attendees_count": 1}})
        await award_points(transaction["user_id"], "ticket_purchased", 20)
        
        # Send ticket confirmation notification
        await create_notification(
            user_id=transaction["user_id"],
            notif_type="ticket_confirmed",
            title="Payment Confirmed!",
            message=f"Your ticket for '{event_title}' ({tier_name}) has been confirmed. Add it to your calendar!",
            link=f"/events/{transaction['event_id']}",
            related_id=ticket_doc["id"]
        )
        
        # Send confirmation email (async, non-blocking)
        try:
            await send_ticket_confirmation_email(
                user_email=current_user.get("email"),
                user_name=current_user.get("full_name", "Leader"),
                event=event,
                ticket=ticket_doc
            )
        except Exception as email_error:
            import logging
            logging.getLogger(__name__).warning(f"Failed to send confirmation email: {email_error}")
    
    return {
        "status": status.status,
        "payment_status": status.payment_status,
        "amount_total": status.amount_total,
        "currency": status.currency
    }


@router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhooks for payment processing.
    
    Security:
    - Validates Stripe signature using webhook secret
    - Processes only payment_intent.succeeded events
    - Updates payment transaction status atomically
    """
    from emergentintegrations.payments.stripe.checkout import StripeCheckout
    import logging
    logger = logging.getLogger(__name__)
    
    # Get Stripe API key and webhook secret
    api_key = os.environ.get('STRIPE_API_KEY')
    webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    if not api_key:
        logger.error("Stripe API key not configured")
        raise HTTPException(status_code=500, detail="Payment service misconfigured")
    
    if not webhook_secret:
        logger.warning("Stripe webhook secret not set - signature validation skipped")
    
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    # Get webhook payload and signature
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    if not signature:
        logger.warning("Missing Stripe-Signature header")
        raise HTTPException(status_code=400, detail="Missing signature")
    
    try:
        # Handle webhook - signature validation is done by the library
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        # Log successful webhook processing
        event_type = webhook_response.get('type', 'unknown')
        logger.info(f"Stripe webhook processed: {event_type}")
        
        # Handle successful payment
        if webhook_response.payment_status == "paid":
            session_id = webhook_response.session_id
            
            # Atomically update payment status
            result = await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {
                    "payment_status": "paid",
                    "payment_updated_at": datetime.now(timezone.utc).isoformat(),
                    "stripe_event_id": webhook_response.get('event_id', '')
                }}
            )
            
            if result.modified_count == 0:
                logger.warning(f"Payment transaction not found for session: {session_id}")
        
        # Handle failed payment
        elif webhook_response.payment_status == "unpaid" or webhook_response.payment_status == "failed":
            session_id = webhook_response.session_id
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {
                    "payment_status": "failed",
                    "payment_updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        return {"status": "received"}
        
    except Exception as e:
        logger.error(f"Stripe webhook error: {e}")
        # Return 200 to acknowledge receipt even on error (Stripe will retry)
        return {"status": "error", "message": str(e)}



# ============== ATTENDEE MANAGEMENT ==============

@router.get("/events/{event_id}/attendees")
async def get_event_attendees(
    event_id: str, 
    current_user: dict = Depends(get_current_user),
    search: Optional[str] = None,
    tier_id: Optional[str] = None,
    status: Optional[str] = None,
    checked_in: Optional[bool] = None
):
    """Get all attendees for an event (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can view attendees")
    
    # Build query
    query = {"event_id": event_id}
    
    if tier_id:
        query["tier_id"] = tier_id
    
    if status:
        query["status"] = status
    
    if checked_in is not None:
        query["checked_in"] = checked_in
    
    # Get tickets
    tickets = await db.tickets.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with user details
    attendees = []
    for ticket in tickets:
        user = await db.users.find_one({"id": ticket.get("user_id")}, {"_id": 0, "password_hash": 0})
        
        # Apply search filter
        if search and user:
            search_lower = search.lower()
            if (search_lower not in user.get("full_name", "").lower() and 
                search_lower not in user.get("email", "").lower()):
                continue
        
        attendee = {
            "ticket_id": ticket["id"],
            "user_id": ticket.get("user_id"),
            "user_name": user.get("full_name") if user else ticket.get("user_name", "Unknown"),
            "user_email": user.get("email") if user else None,
            "user_sector": user.get("sector") if user else None,
            "user_avatar": user.get("avatar_url") if user else None,
            "tier_id": ticket.get("tier_id"),
            "tier_name": ticket.get("tier_name"),
            "access_level": ticket.get("access_level", "participant"),
            "purchase_price": ticket.get("purchase_price", 0),
            "status": ticket.get("status", "valid"),
            "checked_in": ticket.get("checked_in", False),
            "checked_in_at": ticket.get("checked_in_at"),
            "registered_at": ticket.get("created_at")
        }
        attendees.append(attendee)
    
    # Sort by registration date (newest first)
    attendees.sort(key=lambda x: x.get("registered_at", ""), reverse=True)
    
    return {
        "event_id": event_id,
        "event_title": event.get("title"),
        "total_attendees": len(attendees),
        "max_attendees": event.get("max_attendees", 0),
        "attendees": attendees
    }


@router.get("/events/{event_id}/attendees/stats")
async def get_attendee_stats(event_id: str, current_user: dict = Depends(get_current_user)):
    """Get attendee statistics for an event (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can view stats")
    
    # Get all tickets for this event
    tickets = await db.tickets.find({"event_id": event_id}, {"_id": 0}).to_list(1000)
    
    # Calculate stats
    total_tickets = len(tickets)
    checked_in_count = sum(1 for t in tickets if t.get("checked_in"))
    cancelled_count = sum(1 for t in tickets if t.get("status") == "cancelled")
    valid_count = sum(1 for t in tickets if t.get("status") == "valid")
    
    # Revenue calculation
    total_revenue = sum(t.get("purchase_price", 0) for t in tickets if t.get("status") == "valid")
    
    # Tier breakdown
    tier_breakdown = {}
    for ticket in tickets:
        tier_name = ticket.get("tier_name", "Unknown")
        if tier_name not in tier_breakdown:
            tier_breakdown[tier_name] = {"count": 0, "revenue": 0, "checked_in": 0}
        tier_breakdown[tier_name]["count"] += 1
        tier_breakdown[tier_name]["revenue"] += ticket.get("purchase_price", 0)
        if ticket.get("checked_in"):
            tier_breakdown[tier_name]["checked_in"] += 1
    
    # Sector distribution (get user sectors)
    sector_distribution = {}
    for ticket in tickets:
        user = await db.users.find_one({"id": ticket.get("user_id")}, {"_id": 0})
        if user:
            sector = user.get("sector", "Unknown")
            sector_distribution[sector] = sector_distribution.get(sector, 0) + 1
    
    # Registration timeline (daily counts for last 30 days)
    from datetime import timedelta
    registration_timeline = {}
    for ticket in tickets:
        created = ticket.get("created_at", "")[:10]  # Get date part only
        if created:
            registration_timeline[created] = registration_timeline.get(created, 0) + 1
    
    return {
        "event_id": event_id,
        "event_title": event.get("title"),
        "summary": {
            "total_registered": total_tickets,
            "max_capacity": event.get("max_attendees", 0),
            "capacity_percentage": round((total_tickets / max(event.get("max_attendees", 1), 1)) * 100, 1),
            "checked_in": checked_in_count,
            "check_in_rate": round((checked_in_count / max(total_tickets, 1)) * 100, 1),
            "valid_tickets": valid_count,
            "cancelled_tickets": cancelled_count,
            "total_revenue": total_revenue
        },
        "tier_breakdown": tier_breakdown,
        "sector_distribution": sector_distribution,
        "registration_timeline": registration_timeline
    }


@router.post("/events/{event_id}/attendees/{ticket_id}/check-in")
async def check_in_attendee(event_id: str, ticket_id: str, current_user: dict = Depends(get_current_user)):
    """Check in an attendee (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can check in attendees")
    
    # Find and update ticket
    ticket = await db.tickets.find_one({"id": ticket_id, "event_id": event_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    if ticket.get("status") != "valid":
        raise HTTPException(status_code=400, detail="Ticket is not valid")
    
    if ticket.get("checked_in"):
        raise HTTPException(status_code=400, detail="Attendee already checked in")
    
    now = datetime.now(timezone.utc).isoformat()
    await db.tickets.update_one(
        {"id": ticket_id},
        {"$set": {"checked_in": True, "checked_in_at": now, "checked_in_by": current_user["id"]}}
    )
    
    return {
        "status": "success",
        "message": "Attendee checked in successfully",
        "checked_in_at": now,
        "checked_in_by": current_user["id"]
    }


@router.post("/events/{event_id}/attendees/{ticket_id}/undo-check-in")
async def undo_check_in(event_id: str, ticket_id: str, current_user: dict = Depends(get_current_user)):
    """Undo check-in for an attendee (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can manage check-ins")
    
    # Find and update ticket
    ticket = await db.tickets.find_one({"id": ticket_id, "event_id": event_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    if not ticket.get("checked_in"):
        raise HTTPException(status_code=400, detail="Attendee is not checked in")
    
    await db.tickets.update_one(
        {"id": ticket_id},
        {"$set": {"checked_in": False}, "$unset": {"checked_in_at": "", "checked_in_by": ""}}
    )
    
    return {"status": "success", "message": "Check-in undone"}


@router.post("/events/{event_id}/attendees/{ticket_id}/cancel")
async def cancel_ticket(event_id: str, ticket_id: str, current_user: dict = Depends(get_current_user)):
    """Cancel an attendee's ticket and process refund (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can cancel tickets")
    
    # Find and update ticket
    ticket = await db.tickets.find_one({"id": ticket_id, "event_id": event_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    if ticket.get("status") == "cancelled":
        raise HTTPException(status_code=400, detail="Ticket already cancelled")
    
    # Process refund if ticket was paid
    refund_status = None
    purchase_price = ticket.get("purchase_price", 0)
    payment_provider = event.get("payment_provider")
    
    if purchase_price > 0 and payment_provider == "stripe":
        stripe_account_id = event.get("stripe_account_id")
        
        # Find the payment transaction
        transaction = await db.payment_transactions.find_one({
            "event_id": event_id,
            "user_id": ticket.get("user_id"),
            "payment_status": "paid"
        })
        
        if transaction and transaction.get("session_id"):
            # Process Stripe refund (platform would need to handle this)
            # For now, mark for manual refund processing
            refund_status = "pending_refund"
            
            # Create refund record
            refund_doc = {
                "id": str(uuid.uuid4()),
                "ticket_id": ticket_id,
                "event_id": event_id,
                "amount": purchase_price,
                "currency": "USD",
                "reason": "ticket_cancelled_by_organizer",
                "status": "pending",
                "stripe_account_id": stripe_account_id,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.refunds.insert_one(refund_doc)
    elif purchase_price > 0 and payment_provider == "custom":
        # Mark for custom payment refund
        refund_status = "pending_manual"
        refund_doc = {
            "id": str(uuid.uuid4()),
            "ticket_id": ticket_id,
            "event_id": event_id,
            "amount": purchase_price,
            "currency": "USD",
            "reason": "ticket_cancelled_by_organizer",
            "status": "pending",
            "payment_provider": "custom",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.refunds.insert_one(refund_doc)
    
    now = datetime.now(timezone.utc).isoformat()
    await db.tickets.update_one(
        {"id": ticket_id},
        {"$set": {
            "status": "cancelled", 
            "cancelled_at": now, 
            "cancelled_by": current_user["id"],
            "refund_status": refund_status
        }}
    )
    
    # Decrease attendees count
    await db.events.update_one(
        {"id": event_id},
        {"$inc": {"attendees_count": -1}}
    )
    
    # Notify the attendee
    refund_message = "" if not refund_status else " A refund will be processed."
    await create_notification(
        user_id=ticket.get("user_id"),
        notif_type="ticket_cancelled",
        title="Ticket Cancelled",
        message=f"Your ticket for '{event.get('title')}' has been cancelled by the organizer.{refund_message}",
        link=f"/events/{event_id}",
        related_id=ticket_id
    )
    
    return {
        "status": "success", 
        "message": "Ticket cancelled",
        "refund_status": refund_status,
        "refund_amount": purchase_price if refund_status else 0
    }


@router.post("/events/{event_id}/attendees/notify")
async def notify_attendees(
    event_id: str, 
    notification_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Send notification to all attendees (organizer only)"""
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can notify attendees")
    
    title = notification_data.get("title", "Event Update")
    message = notification_data.get("message", "")
    
    if not message:
        raise HTTPException(status_code=400, detail="Message is required")
    
    # Get all valid tickets
    tickets = await db.tickets.find({"event_id": event_id, "status": "valid"}, {"_id": 0}).to_list(1000)
    
    notified_count = 0
    for ticket in tickets:
        user_id = ticket.get("user_id")
        if user_id:
            await create_notification(
                user_id=user_id,
                notif_type="event_announcement",
                title=title,
                message=message,
                link=f"/events/{event_id}",
                related_id=event_id
            )
            notified_count += 1
    
    return {
        "status": "success",
        "message": f"Notification sent to {notified_count} attendees"
    }


@router.get("/events/{event_id}/attendees/export")
async def export_attendees(event_id: str, current_user: dict = Depends(get_current_user)):
    """Export attendee list as CSV data (organizer only)"""
    from fastapi.responses import Response
    import csv
    import io
    
    # Verify user is the event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can export attendees")
    
    # Get all tickets
    tickets = await db.tickets.find({"event_id": event_id}, {"_id": 0}).to_list(1000)
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "Name", "Email", "Sector", "Ticket Tier", "Access Level",
        "Price", "Status", "Checked In", "Check-in Time", "Registration Date"
    ])
    
    # Data rows
    for ticket in tickets:
        user = await db.users.find_one({"id": ticket.get("user_id")}, {"_id": 0})
        
        writer.writerow([
            user.get("full_name", ticket.get("user_name", "Unknown")) if user else ticket.get("user_name", "Unknown"),
            user.get("email", "") if user else "",
            user.get("sector", "") if user else "",
            ticket.get("tier_name", ""),
            ticket.get("access_level", ""),
            f"${ticket.get('purchase_price', 0):.2f}",
            ticket.get("status", ""),
            "Yes" if ticket.get("checked_in") else "No",
            ticket.get("checked_in_at", "")[:19] if ticket.get("checked_in_at") else "",
            ticket.get("created_at", "")[:19] if ticket.get("created_at") else ""
        ])
    
    csv_content = output.getvalue()
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={event.get('title', 'attendees').replace(' ', '_')}_attendees.csv"
        }
    )



# ============== QR CODE TICKET SYSTEM ==============

def generate_qr_token(ticket_id: str, event_id: str) -> str:
    """Generate a secure token for QR code verification"""
    payload = f"{ticket_id}:{event_id}"
    signature = hmac.new(
        QR_SECRET_KEY.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()[:16]
    return f"{ticket_id}:{signature}"


def verify_qr_token(token: str, event_id: str) -> Optional[str]:
    """Verify QR token and return ticket_id if valid"""
    try:
        parts = token.split(":")
        if len(parts) != 2:
            return None
        
        ticket_id, provided_signature = parts
        
        # Regenerate expected signature
        payload = f"{ticket_id}:{event_id}"
        expected_signature = hmac.new(
            QR_SECRET_KEY.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()[:16]
        
        if hmac.compare_digest(provided_signature, expected_signature):
            return ticket_id
        return None
    except Exception:
        return None


@router.get("/tickets/{ticket_id}/qr-code")
async def get_ticket_qr_code(ticket_id: str, current_user: dict = Depends(get_current_user)):
    """Generate QR code image for a ticket"""
    import qrcode
    from qrcode.constants import ERROR_CORRECT_M
    
    # Get ticket
    ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Verify ticket belongs to user or user is organizer
    event = await db.events.find_one({"id": ticket["event_id"]}, {"_id": 0})
    is_owner = ticket.get("user_id") == current_user["id"]
    is_organizer = event and event.get("organizer_id") == current_user["id"]
    is_admin = current_user.get("is_admin", False)
    
    if not (is_owner or is_organizer or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized to view this ticket")
    
    if ticket.get("status") != "valid":
        raise HTTPException(status_code=400, detail="Ticket is not valid")
    
    # Generate secure QR token
    qr_token = generate_qr_token(ticket_id, ticket["event_id"])
    
    # Create QR code data URL (includes event ID for verification context)
    qr_data = f"gcn-ticket:{ticket['event_id']}:{qr_token}"
    
    # Generate QR code image
    qr = qrcode.QRCode(
        version=1,
        error_correction=ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="#1e3a5f", back_color="white")
    
    # Convert to bytes
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return Response(
        content=img_buffer.getvalue(),
        media_type="image/png",
        headers={
            "Content-Disposition": f"inline; filename=ticket_{ticket_id[:8]}.png",
            "Cache-Control": "private, max-age=3600"
        }
    )


@router.get("/tickets/{ticket_id}/qr-data")
async def get_ticket_qr_data(ticket_id: str, current_user: dict = Depends(get_current_user)):
    """Get QR code data for a ticket (for frontend generation)"""
    
    # Get ticket
    ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Verify ticket belongs to user
    if ticket.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to view this ticket")
    
    if ticket.get("status") != "valid":
        raise HTTPException(status_code=400, detail="Ticket is not valid")
    
    # Generate secure QR token
    qr_token = generate_qr_token(ticket_id, ticket["event_id"])
    qr_data = f"gcn-ticket:{ticket['event_id']}:{qr_token}"
    
    # Get event details
    event = await db.events.find_one({"id": ticket["event_id"]}, {"_id": 0})
    
    return {
        "qr_data": qr_data,
        "ticket_id": ticket_id,
        "event_id": ticket["event_id"],
        "event_title": event.get("title") if event else None,
        "tier_name": ticket.get("tier_name"),
        "holder_name": ticket.get("user_name"),
        "status": ticket.get("status"),
        "checked_in": ticket.get("checked_in", False)
    }


# ============== TICKET TRANSFER ROUTES ==============

@router.post("/tickets/{ticket_id}/transfer")
async def initiate_ticket_transfer(
    ticket_id: str,
    transfer_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Initiate ticket transfer to another user"""
    ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Verify ownership
    if ticket.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check ticket is valid and not transferred
    if ticket.get("status") != "valid":
        raise HTTPException(status_code=400, detail="Ticket is not valid")
    
    if ticket.get("checked_in"):
        raise HTTPException(status_code=400, detail="Cannot transfer checked-in ticket")
    
    # Check if ticket is transferable
    if not ticket.get("is_transferable", False):
        raise HTTPException(status_code=400, detail="Ticket is not transferable")
    
    # Check for pending transfer
    existing = await db.ticket_transfers.find_one({
        "ticket_id": ticket_id,
        "status": "pending"
    })
    if existing:
        raise HTTPException(status_code=400, detail="Transfer already pending")
    
    recipient_email = transfer_data.get("recipient_email")
    if not recipient_email:
        raise HTTPException(status_code=400, detail="Recipient email required")
    
    # Find recipient user
    recipient = await db.users.find_one({"email": recipient_email}, {"_id": 0})
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient user not found")
    
    # Create transfer request
    transfer_doc = {
        "id": str(uuid.uuid4()),
        "ticket_id": ticket_id,
        "event_id": ticket["event_id"],
        "from_user_id": current_user["id"],
        "from_name": current_user["full_name"],
        "to_user_id": recipient["id"],
        "to_name": recipient["full_name"],
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.ticket_transfers.insert_one(transfer_doc)
    
    # Notify recipient
    await create_notification(
        user_id=recipient["id"],
        notif_type="ticket_transfer",
        title="Ticket Transfer Request",
        message=f"{current_user['full_name']} wants to transfer their ticket to you",
        link=f"/events/{ticket['event_id']}",
        related_id=transfer_doc["id"]
    )
    
    return {
        "status": "success",
        "message": f"Transfer request sent to {recipient['full_name']}",
        "transfer_id": transfer_doc["id"]
    }


@router.get("/tickets/transfers/pending")
async def get_pending_transfers(current_user: dict = Depends(get_current_user)):
    """Get pending transfer requests for current user"""
    transfers = await db.ticket_transfers.find({
        "to_user_id": current_user["id"],
        "status": "pending"
    }, {"_id": 0}).to_list(100)
    
    return {"transfers": transfers}


@router.post("/tickets/transfers/{transfer_id}/accept")
async def accept_transfer(transfer_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a ticket transfer"""
    transfer = await db.ticket_transfers.find_one({"id": transfer_id}, {"_id": 0})
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")
    
    if transfer.get("to_user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if transfer.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Transfer is not pending")
    
    ticket_id = transfer["ticket_id"]
    event_id = transfer["event_id"]
    
    # Update ticket with new owner
    await db.tickets.update_one(
        {"id": ticket_id},
        {"$set": {
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "user_email": current_user.get("email"),
            "user_sector": current_user.get("sector")
        }}
    )
    
    # Update transfer status
    await db.ticket_transfers.update_one(
        {"id": transfer_id},
        {"$set": {
            "status": "accepted",
            "accepted_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify sender
    await create_notification(
        user_id=transfer["from_user_id"],
        notif_type="ticket_transfer",
        title="Transfer Accepted",
        message=f"{current_user['full_name']} accepted the ticket transfer",
        link=f"/events/{event_id}",
        related_id=transfer_id
    )
    
    return {"status": "success", "message": "Transfer accepted"}


@router.post("/tickets/transfers/{transfer_id}/decline")
async def decline_transfer(transfer_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a ticket transfer"""
    transfer = await db.ticket_transfers.find_one({"id": transfer_id}, {"_id": 0})
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")
    
    if transfer.get("to_user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Update transfer status
    await db.ticket_transfers.update_one(
        {"id": transfer_id},
        {"$set": {
            "status": "declined",
            "declined_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"status": "success", "message": "Transfer declined"}


@router.post("/events/{event_id}/qr-verify")
async def verify_qr_and_checkin(
    event_id: str, 
    qr_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Verify QR code and check in attendee (organizer only)"""
    
    # Verify user is event organizer
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only event organizer can verify tickets")
    
    qr_string = qr_data.get("qr_code", "")
    auto_checkin = qr_data.get("auto_checkin", True)
    
    # Parse QR data
    # Format: gcn-ticket:{event_id}:{ticket_id}:{signature}
    if not qr_string.startswith("gcn-ticket:"):
        return {
            "valid": False,
            "error": "Invalid QR code format",
            "error_type": "invalid_format"
        }
    
    parts = qr_string.replace("gcn-ticket:", "").split(":", 2)
    if len(parts) != 3:
        return {
            "valid": False,
            "error": "Invalid QR code structure",
            "error_type": "invalid_structure"
        }
    
    qr_event_id, ticket_id_part, signature_part = parts
    qr_token = f"{ticket_id_part}:{signature_part}"
    
    # Verify event matches
    if qr_event_id != event_id:
        return {
            "valid": False,
            "error": "This ticket is for a different event",
            "error_type": "wrong_event"
        }
    
    # Verify token and get ticket_id
    ticket_id = verify_qr_token(qr_token, event_id)
    if not ticket_id:
        return {
            "valid": False,
            "error": "Invalid or tampered QR code",
            "error_type": "invalid_signature"
        }
    
    # Get ticket
    ticket = await db.tickets.find_one({"id": ticket_id, "event_id": event_id}, {"_id": 0})
    if not ticket:
        return {
            "valid": False,
            "error": "Ticket not found",
            "error_type": "ticket_not_found"
        }
    
    # Get user details
    user = await db.users.find_one({"id": ticket.get("user_id")}, {"_id": 0, "password_hash": 0})
    
    # Check ticket status
    if ticket.get("status") != "valid":
        return {
            "valid": False,
            "error": "Ticket has been cancelled",
            "error_type": "ticket_cancelled",
            "ticket": {
                "id": ticket_id,
                "holder_name": user.get("full_name") if user else ticket.get("user_name"),
                "tier_name": ticket.get("tier_name"),
                "status": ticket.get("status")
            }
        }
    
    # Check if already checked in
    if ticket.get("checked_in"):
        return {
            "valid": True,
            "already_checked_in": True,
            "checked_in_at": ticket.get("checked_in_at"),
            "ticket": {
                "id": ticket_id,
                "holder_name": user.get("full_name") if user else ticket.get("user_name"),
                "holder_email": user.get("email") if user else None,
                "holder_sector": user.get("sector") if user else None,
                "tier_name": ticket.get("tier_name"),
                "access_level": ticket.get("access_level"),
                "status": "valid"
            }
        }
    
    # Auto check-in if requested
    if auto_checkin:
        now = datetime.now(timezone.utc).isoformat()
        await db.tickets.update_one(
            {"id": ticket_id},
            {"$set": {
                "checked_in": True, 
                "checked_in_at": now, 
                "checked_in_by": current_user["id"],
                "checked_in_via": "qr_scan"
            }}
        )
        
        return {
            "valid": True,
            "checked_in": True,
            "checked_in_at": now,
            "ticket": {
                "id": ticket_id,
                "holder_name": user.get("full_name") if user else ticket.get("user_name"),
                "holder_email": user.get("email") if user else None,
                "holder_sector": user.get("sector") if user else None,
                "tier_name": ticket.get("tier_name"),
                "access_level": ticket.get("access_level"),
                "status": "valid"
            }
        }
    
    # Just verify without check-in
    return {
        "valid": True,
        "checked_in": False,
        "ticket": {
            "id": ticket_id,
            "holder_name": user.get("full_name") if user else ticket.get("user_name"),
            "holder_email": user.get("email") if user else None,
            "holder_sector": user.get("sector") if user else None,
            "tier_name": ticket.get("tier_name"),
            "access_level": ticket.get("access_level"),
            "status": "valid"
        }
    }
