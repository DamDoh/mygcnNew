"""
Council Rooms Weekly Digest System
- Generates weekly activity summaries per room
- Sends digest emails to all room members
- Scheduled background task
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from datetime import datetime, timezone, timedelta
from typing import List, Optional
import uuid
import os
import asyncio

from core.database import db
from core.auth import get_current_user
from core.notifications import create_notification

router = APIRouter(tags=["Council Room Digests"])

RESEND_API_KEY = os.environ.get("RESEND_API_KEY")


def get_digest_email_html(
    user_name: str,
    room_title: str,
    week_start: str,
    week_end: str,
    stats: dict,
    highlights: List[dict],
    upcoming_meetings: List[dict],
    room_url: str,
    custom_message: str = ""
) -> str:
    """Generate HTML email for weekly digest"""
    
    # Build custom message section
    custom_message_html = ""
    if custom_message and custom_message.strip():
        custom_message_html = f'''
        <div style="margin: 20px 0; background: #f0f9ff; border-left: 4px solid #3b82f6; padding: 16px; border-radius: 0 8px 8px 0;">
            <p style="color: #1e40af; font-size: 14px; margin: 0; font-style: italic;">
                💬 {custom_message}
            </p>
        </div>
        '''
    
    # Build highlights section
    highlights_html = ""
    if highlights:
        highlights_items = "".join([
            f'<li style="padding: 8px 0; border-bottom: 1px solid #e5e7eb;">{h["text"]}</li>'
            for h in highlights[:5]
        ])
        highlights_html = f'''
        <div style="margin: 20px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 12px 0; font-size: 16px;">📌 Highlights</h3>
            <ul style="margin: 0; padding-left: 20px; color: #4b5563;">
                {highlights_items}
            </ul>
        </div>
        '''
    
    # Build meetings section
    meetings_html = ""
    if upcoming_meetings:
        meetings_items = "".join([
            f'''<div style="background: #fef3c7; padding: 12px; border-radius: 8px; margin-bottom: 8px;">
                <strong style="color: #92400e;">{m["title"]}</strong><br>
                <span style="color: #b45309; font-size: 14px;">📅 {m["time"]}</span>
            </div>'''
            for m in upcoming_meetings[:3]
        ])
        meetings_html = f'''
        <div style="margin: 20px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 12px 0; font-size: 16px;">📅 Upcoming Meetings</h3>
            {meetings_items}
        </div>
        '''
    
    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Manrope', 'Segoe UI', Arial, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%); padding: 30px; text-align: center;">
                            <h1 style="color: #d4af37; margin: 0; font-size: 28px; font-weight: bold;">GCN</h1>
                            <p style="color: #94a3b8; margin: 8px 0 0 0; font-size: 14px;">Global Council of Nations</p>
                        </td>
                    </tr>
                    
                    <!-- Digest Badge -->
                    <tr>
                        <td style="padding: 30px 40px 0 40px; text-align: center;">
                            <span style="display: inline-block; background-color: #3b82f6; color: white; padding: 8px 20px; border-radius: 20px; font-size: 14px; font-weight: 600;">
                                📊 Weekly Digest
                            </span>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 30px 40px;">
                            <h2 style="color: #1e293b; margin: 0 0 8px 0; font-size: 22px;">
                                Hi {user_name},
                            </h2>
                            <p style="color: #64748b; font-size: 14px; margin: 0 0 20px 0;">
                                Here's your weekly summary for <strong style="color: #1e3a5f;">{room_title}</strong>
                            </p>
                            <p style="color: #94a3b8; font-size: 12px; margin: 0 0 20px 0;">
                                {week_start} - {week_end}
                            </p>
                            
                            <!-- Stats Grid -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom: 20px;">
                                <tr>
                                    <td width="25%" style="padding: 10px; text-align: center;">
                                        <div style="background: #eff6ff; border-radius: 8px; padding: 15px;">
                                            <p style="color: #3b82f6; font-size: 24px; font-weight: bold; margin: 0;">{stats.get("messages", 0)}</p>
                                            <p style="color: #64748b; font-size: 12px; margin: 4px 0 0 0;">Messages</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 10px; text-align: center;">
                                        <div style="background: #f0fdf4; border-radius: 8px; padding: 15px;">
                                            <p style="color: #22c55e; font-size: 24px; font-weight: bold; margin: 0;">{stats.get("tasks_completed", 0)}</p>
                                            <p style="color: #64748b; font-size: 12px; margin: 4px 0 0 0;">Tasks Done</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 10px; text-align: center;">
                                        <div style="background: #fef3c7; border-radius: 8px; padding: 15px;">
                                            <p style="color: #f59e0b; font-size: 24px; font-weight: bold; margin: 0;">{stats.get("decisions", 0)}</p>
                                            <p style="color: #64748b; font-size: 12px; margin: 4px 0 0 0;">Decisions</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 10px; text-align: center;">
                                        <div style="background: #fae8ff; border-radius: 8px; padding: 15px;">
                                            <p style="color: #a855f7; font-size: 24px; font-weight: bold; margin: 0;">{stats.get("resources", 0)}</p>
                                            <p style="color: #64748b; font-size: 12px; margin: 4px 0 0 0;">Resources</p>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                            
                            {custom_message_html}
                            {highlights_html}
                            {meetings_html}
                            
                            <!-- CTA Button -->
                            <table width="100%" cellpadding="0" cellspacing="0" style="margin-top: 30px;">
                                <tr>
                                    <td align="center">
                                        <a href="{room_url}" style="display: inline-block; background-color: #1e3a5f; color: white; padding: 14px 35px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 16px;">
                                            Open Council Room
                                        </a>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 25px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                You're receiving this because you're a member of this Council Room.<br>
                                <a href="#" style="color: #64748b;">Manage digest preferences</a>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
'''


async def generate_room_digest(room_id: str, days: int = 7) -> dict:
    """Generate activity digest for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        return None
    
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=days)
    week_start = week_ago.strftime("%b %d")
    week_end = now.strftime("%b %d, %Y")
    
    # Count messages this week
    messages = room.get("messages", [])
    recent_messages = [
        m for m in messages 
        if m.get("created_at") and datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")) > week_ago
    ]
    
    # Count tasks completed
    tasks_completed = 0
    if room.get("action_plan") and room["action_plan"].get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("completed") and task.get("completed_at"):
                    try:
                        completed_at = datetime.fromisoformat(task["completed_at"].replace("Z", "+00:00"))
                        if completed_at > week_ago:
                            tasks_completed += 1
                    except (ValueError, KeyError):
                        pass
    
    # Count decisions this week
    decisions = room.get("decisions", [])
    recent_decisions = [
        d for d in decisions
        if d.get("created_at") and datetime.fromisoformat(d["created_at"].replace("Z", "+00:00")) > week_ago
    ]
    
    # Count resources added this week
    resources_added = await db.resources.count_documents({
        "room_id": room_id,
        "created_at": {"$gte": week_ago.isoformat()}
    })
    
    # Get upcoming meetings
    upcoming_meetings_cursor = db.council_room_meetings.find({
        "room_id": room_id,
        "status": "scheduled",
        "scheduled_time": {"$gte": now.isoformat()}
    }).sort("scheduled_time", 1).limit(3)
    upcoming_meetings_raw = await upcoming_meetings_cursor.to_list(3)
    
    upcoming_meetings = []
    for m in upcoming_meetings_raw:
        try:
            meeting_time = datetime.fromisoformat(m["scheduled_time"].replace("Z", "+00:00"))
            upcoming_meetings.append({
                "title": m.get("title", "Meeting"),
                "time": meeting_time.strftime("%b %d at %I:%M %p")
            })
        except (ValueError, KeyError):
            pass
    
    # Generate highlights
    highlights = []
    
    # Top contributors
    if recent_messages:
        contributor_counts = {}
        for msg in recent_messages:
            name = msg.get("user_name", "Unknown")
            contributor_counts[name] = contributor_counts.get(name, 0) + 1
        top_contributor = max(contributor_counts, key=contributor_counts.get)
        highlights.append({
            "text": f"🌟 {top_contributor} was the most active contributor ({contributor_counts[top_contributor]} messages)"
        })
    
    # Decisions made
    for decision in recent_decisions[:2]:
        status = decision.get("status", "open")
        result = decision.get("result", "")
        if status == "resolved":
            highlights.append({
                "text": f"✅ Decision resolved: {decision.get('title', 'Unknown')} → {result}"
            })
        else:
            vote_count = len(decision.get("votes", []))
            highlights.append({
                "text": f"🗳️ Active vote: {decision.get('title', 'Unknown')} ({vote_count} votes)"
            })
    
    # Milestones
    if tasks_completed > 0:
        highlights.append({
            "text": f"🎯 {tasks_completed} task{'s' if tasks_completed != 1 else ''} completed this week"
        })
    
    stats = {
        "messages": len(recent_messages),
        "tasks_completed": tasks_completed,
        "decisions": len(recent_decisions),
        "resources": resources_added
    }
    
    return {
        "room_id": room_id,
        "room_title": room.get("title", "Council Room"),
        "week_start": week_start,
        "week_end": week_end,
        "stats": stats,
        "highlights": highlights,
        "upcoming_meetings": upcoming_meetings,
        "member_ids": [m["user_id"] for m in room.get("members", [])]
    }


async def send_digest_email(user: dict, digest: dict):
    """Send digest email to a user"""
    if not RESEND_API_KEY:
        logger.warning(f"Resend API key not configured, skipping digest email for {user.get('email')}")
        return
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        room_url = f"https://gcn-leaders-1.preview.emergentagent.com/council-rooms/{digest['room_id']}"
        
        html = get_digest_email_html(
            user_name=user.get("full_name", "Member"),
            room_title=digest["room_title"],
            week_start=digest["week_start"],
            week_end=digest["week_end"],
            stats=digest["stats"],
            highlights=digest["highlights"],
            upcoming_meetings=digest["upcoming_meetings"],
            room_url=room_url
        )
        
        resend.Emails.send({
            "from": "GCN <noreply@updates.emergent.sh>",
            "to": user["email"],
            "subject": f"📊 Weekly Digest: {digest['room_title']}",
            "html": html
        })
        
        logger.info(f"Weekly digest sent to {user['email']} for room {digest['room_title']}")
        
    except Exception as e:
        logger.error(f"Failed to send digest email: {e}")


async def send_all_weekly_digests():
    """Send weekly digests for all active council rooms"""
    # Get all active rooms with members
    rooms = await db.council_rooms.find(
        {"status": "active"},
        {"_id": 0, "id": 1}
    ).to_list(1000)
    
    for room in rooms:
        try:
            digest = await generate_room_digest(room["id"])
            if not digest:
                continue
            
            # Skip if no activity this week
            if digest["stats"]["messages"] == 0 and digest["stats"]["tasks_completed"] == 0:
                continue
            
            # Get member details
            members = await db.users.find(
                {"id": {"$in": digest["member_ids"]}},
                {"_id": 0, "id": 1, "email": 1, "full_name": 1, "digest_preferences": 1}
            ).to_list(100)
            
            for member in members:
                # Check if user has opted out of digests
                prefs = member.get("digest_preferences", {})
                if prefs.get("council_rooms_disabled"):
                    continue
                
                await send_digest_email(member, digest)
                
        except Exception as e:
            logger.error(f"Failed to process digest for room {room['id']}: {e}")


# ============== API ENDPOINTS ==============

@router.get("/council-rooms/{room_id}/digest/preview")
async def preview_digest(room_id: str, current_user: dict = Depends(get_current_user)):
    """Preview the weekly digest for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    digest = await generate_room_digest(room_id)
    if not digest:
        raise HTTPException(status_code=404, detail="Could not generate digest")
    
    # Remove member_ids from response
    digest.pop("member_ids", None)
    
    return {"digest": digest}


@router.post("/council-rooms/{room_id}/digest/send-now")
async def send_digest_now(
    room_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Manually trigger digest send for a room (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if leader
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only leaders can send digests")
    
    digest = await generate_room_digest(room_id)
    if not digest:
        raise HTTPException(status_code=400, detail="Could not generate digest")
    
    # Get members
    members = await db.users.find(
        {"id": {"$in": digest["member_ids"]}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1}
    ).to_list(100)
    
    # Send to all members in background
    for member in members:
        background_tasks.add_task(send_digest_email, member, digest)
    
    return {"message": f"Digest being sent to {len(members)} members"}


@router.patch("/users/me/digest-preferences")
async def update_digest_preferences(
    preferences: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update user's digest email preferences"""
    allowed_keys = ["council_rooms_disabled", "frequency"]
    
    update_fields = {
        f"digest_preferences.{k}": v 
        for k, v in preferences.items() 
        if k in allowed_keys
    }
    
    if update_fields:
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": update_fields}
        )
    
    return {"message": "Preferences updated"}


@router.get("/users/me/digest-preferences")
async def get_digest_preferences(current_user: dict = Depends(get_current_user)):
    """Get user's digest email preferences"""
    user = await db.users.find_one(
        {"id": current_user["id"]},
        {"_id": 0, "digest_preferences": 1}
    )
    
    return {
        "preferences": user.get("digest_preferences", {
            "council_rooms_disabled": False,
            "frequency": "weekly"
        })
    }


# ============== ROOM DIGEST CONFIGURATION (Leaders Only) ==============

DEFAULT_DIGEST_CONFIG = {
    "frequency": "weekly",  # daily, weekly, monthly
    "send_day": "monday",   # For weekly: monday-sunday, For monthly: 1-28
    "send_time": "09:00",   # 24h format in UTC
    "sections": {
        "activity_stats": True,
        "top_contributors": True,
        "recent_decisions": True,
        "upcoming_meetings": True,
        "new_resources": True,
        "overdue_tasks": True,
        "milestones": True,
        "custom_message": ""
    },
    "enabled": True
}


@router.get("/council-rooms/{room_id}/digest/config")
async def get_digest_config(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get digest configuration for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "digest_config": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    config = room.get("digest_config", DEFAULT_DIGEST_CONFIG)
    return {"config": config}


@router.patch("/council-rooms/{room_id}/digest/config")
async def update_digest_config(
    room_id: str,
    config_update: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update digest configuration (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "digest_config": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if leader
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can update digest config")
    
    # Validate frequency
    if "frequency" in config_update:
        if config_update["frequency"] not in ["daily", "weekly", "monthly"]:
            raise HTTPException(status_code=400, detail="Invalid frequency. Must be daily, weekly, or monthly")
    
    # Validate send_day based on frequency
    if "send_day" in config_update:
        send_day = config_update["send_day"]
        # Determine current/new frequency
        current_config = room.get("digest_config", DEFAULT_DIGEST_CONFIG.copy())
        frequency = config_update.get("frequency", current_config.get("frequency", "weekly"))
        
        if frequency == "weekly":
            # For weekly, send_day should be a day name
            valid_days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            if isinstance(send_day, str) and send_day.lower() not in valid_days:
                raise HTTPException(status_code=400, detail="Invalid send_day for weekly digest")
        elif frequency == "monthly":
            # For monthly, send_day should be an integer 1-28
            try:
                day_num = int(send_day)
                if day_num < 1 or day_num > 28:
                    raise HTTPException(status_code=400, detail="Invalid send_day for monthly digest. Must be 1-28")
            except (ValueError, TypeError):
                raise HTTPException(status_code=400, detail="Invalid send_day for monthly digest. Must be a number 1-28")
    
    # Validate sections
    allowed_sections = ["activity_stats", "top_contributors", "recent_decisions", 
                        "upcoming_meetings", "new_resources", "overdue_tasks", 
                        "milestones", "custom_message"]
    
    if "sections" in config_update:
        for key in config_update["sections"]:
            if key not in allowed_sections:
                raise HTTPException(status_code=400, detail=f"Invalid section: {key}")
    
    # Merge with existing config
    current_config = room.get("digest_config", DEFAULT_DIGEST_CONFIG.copy())
    
    for key, value in config_update.items():
        if key == "sections":
            if "sections" not in current_config:
                current_config["sections"] = DEFAULT_DIGEST_CONFIG["sections"].copy()
            current_config["sections"].update(value)
        else:
            current_config[key] = value
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$set": {"digest_config": current_config}}
    )
    
    return {"config": current_config, "message": "Digest configuration updated"}


@router.get("/council-rooms/{room_id}/digest/schedule")
async def get_digest_schedule(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get next scheduled digest time for a room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "digest_config": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    config = room.get("digest_config", DEFAULT_DIGEST_CONFIG)
    
    if not config.get("enabled", True):
        return {"next_digest": None, "message": "Digests are disabled for this room"}
    
    now = datetime.now(timezone.utc)
    frequency = config.get("frequency", "weekly")
    send_time = config.get("send_time", "09:00")
    
    try:
        hour, minute = map(int, send_time.split(":"))
    except (ValueError, AttributeError):
        hour, minute = 9, 0
    
    if frequency == "daily":
        next_send = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_send <= now:
            next_send += timedelta(days=1)
    
    elif frequency == "weekly":
        days_map = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
                    "friday": 4, "saturday": 5, "sunday": 6}
        target_day = days_map.get(config.get("send_day", "monday").lower(), 0)
        days_ahead = target_day - now.weekday()
        if days_ahead < 0 or (days_ahead == 0 and now.hour >= hour):
            days_ahead += 7
        next_send = now + timedelta(days=days_ahead)
        next_send = next_send.replace(hour=hour, minute=minute, second=0, microsecond=0)
    
    else:  # monthly
        send_day = config.get("send_day", 1)
        if isinstance(send_day, str):
            try:
                send_day = int(send_day)
            except ValueError:
                send_day = 1
        send_day = min(max(send_day, 1), 28)  # Clamp to 1-28
        
        next_send = now.replace(day=send_day, hour=hour, minute=minute, second=0, microsecond=0)
        if next_send <= now:
            # Move to next month
            if now.month == 12:
                next_send = next_send.replace(year=now.year + 1, month=1)
            else:
                next_send = next_send.replace(month=now.month + 1)
    
    return {
        "next_digest": next_send.isoformat(),
        "frequency": frequency,
        "enabled": config.get("enabled", True)
    }


@router.get("/council-rooms/{room_id}/digest/email-preview")
async def get_digest_email_preview(room_id: str, current_user: dict = Depends(get_current_user)):
    """Generate a live preview of the digest email HTML"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "digest_config": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if leader/facilitator
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can preview digest")
    
    # Generate digest data
    digest = await generate_room_digest(room_id)
    if not digest:
        raise HTTPException(status_code=400, detail="Could not generate digest preview")
    
    # Get room config for custom message
    config = room.get("digest_config", DEFAULT_DIGEST_CONFIG)
    custom_message = config.get("sections", {}).get("custom_message", "")
    
    # Generate the HTML preview
    room_url = f"https://gcn-leaders-1.preview.emergentagent.com/council-rooms/{room_id}"
    
    html = get_digest_email_html(
        user_name=current_user.get("full_name", "Member"),
        room_title=digest["room_title"],
        week_start=digest["week_start"],
        week_end=digest["week_end"],
        stats=digest["stats"],
        highlights=digest["highlights"],
        upcoming_meetings=digest["upcoming_meetings"],
        room_url=room_url,
        custom_message=custom_message
    )
    
    return {
        "html": html,
        "preview_data": {
            "room_title": digest["room_title"],
            "period": f"{digest['week_start']} - {digest['week_end']}",
            "stats": digest["stats"],
            "highlights_count": len(digest["highlights"]),
            "meetings_count": len(digest["upcoming_meetings"]),
            "custom_message": custom_message
        }
    }

