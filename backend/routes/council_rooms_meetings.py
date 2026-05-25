"""
Council Rooms Enhanced Meeting System
- Meeting links (Zoom, Google Meet, Teams, etc.)
- Email reminders using Resend
- In-app notifications
- Time zone aware scheduling
- RSVP management
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid
import os
import asyncio
from zoneinfo import ZoneInfo

from core.database import db
from core.auth import get_current_user
from core.notifications import create_notification

router = APIRouter(tags=["Council Room Meetings"])

# Common timezones for global leaders
COMMON_TIMEZONES = [
    {"value": "UTC", "label": "UTC (Coordinated Universal Time)", "offset": "+00:00"},
    {"value": "America/New_York", "label": "New York (EST/EDT)", "offset": "-05:00"},
    {"value": "America/Los_Angeles", "label": "Los Angeles (PST/PDT)", "offset": "-08:00"},
    {"value": "America/Chicago", "label": "Chicago (CST/CDT)", "offset": "-06:00"},
    {"value": "Europe/London", "label": "London (GMT/BST)", "offset": "+00:00"},
    {"value": "Europe/Paris", "label": "Paris (CET/CEST)", "offset": "+01:00"},
    {"value": "Europe/Berlin", "label": "Berlin (CET/CEST)", "offset": "+01:00"},
    {"value": "Asia/Tokyo", "label": "Tokyo (JST)", "offset": "+09:00"},
    {"value": "Asia/Shanghai", "label": "Shanghai (CST)", "offset": "+08:00"},
    {"value": "Asia/Singapore", "label": "Singapore (SGT)", "offset": "+08:00"},
    {"value": "Asia/Dubai", "label": "Dubai (GST)", "offset": "+04:00"},
    {"value": "Asia/Kolkata", "label": "Mumbai (IST)", "offset": "+05:30"},
    {"value": "Australia/Sydney", "label": "Sydney (AEST/AEDT)", "offset": "+11:00"},
    {"value": "Africa/Johannesburg", "label": "Johannesburg (SAST)", "offset": "+02:00"},
    {"value": "Pacific/Auckland", "label": "Auckland (NZST/NZDT)", "offset": "+13:00"},
]

MEETING_PLATFORMS = [
    {"value": "zoom", "label": "Zoom", "icon": "video-camera"},
    {"value": "google_meet", "label": "Google Meet", "icon": "google-logo"},
    {"value": "microsoft_teams", "label": "Microsoft Teams", "icon": "microsoft-teams-logo"},
    {"value": "webex", "label": "Cisco Webex", "icon": "video"},
    {"value": "other", "label": "Other", "icon": "link"},
    {"value": "in_person", "label": "In Person", "icon": "map-pin"},
]

RESEND_API_KEY = os.environ.get("RESEND_API_KEY")


def convert_to_timezone(dt_str: str, target_tz: str) -> dict:
    """Convert datetime string to target timezone"""
    try:
        # Parse the datetime
        if "T" in dt_str:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        else:
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("UTC"))
        
        # Ensure timezone aware
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        
        # Convert to target timezone
        target_zone = ZoneInfo(target_tz)
        local_dt = dt.astimezone(target_zone)
        
        return {
            "datetime": local_dt.isoformat(),
            "formatted": local_dt.strftime("%B %d, %Y at %I:%M %p"),
            "date": local_dt.strftime("%Y-%m-%d"),
            "time": local_dt.strftime("%H:%M"),
            "timezone": target_tz,
            "timezone_abbr": local_dt.strftime("%Z")
        }
    except Exception as e:
        return {"error": str(e), "original": dt_str}


async def send_meeting_reminder_email(meeting: dict, user: dict, reminder_type: str = "upcoming"):
    """Send meeting reminder email using Resend"""
    if not RESEND_API_KEY:
        logger.warning("Resend API key not configured, skipping email")
        return
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        # Get user's timezone
        user_tz = user.get("timezone", "UTC")
        local_time = convert_to_timezone(meeting["scheduled_time"], user_tz)
        
        # Build meeting link section
        meeting_link_html = ""
        if meeting.get("meeting_link"):
            platform_label = next(
                (p["label"] for p in MEETING_PLATFORMS if p["value"] == meeting.get("platform", "other")),
                "Meeting"
            )
            meeting_link_html = f'''
            <div style="background: #f0f7ff; padding: 16px; border-radius: 8px; margin: 16px 0;">
                <p style="margin: 0 0 8px 0; font-weight: 600;">Join {platform_label}:</p>
                <a href="{meeting['meeting_link']}" style="color: #1a4480; font-size: 16px;">{meeting['meeting_link']}</a>
            </div>
            '''
        
        # Build agenda section
        agenda_html = ""
        if meeting.get("agenda") and len(meeting["agenda"]) > 0:
            agenda_items = "".join([f"<li>{item}</li>" for item in meeting["agenda"]])
            agenda_html = f'''
            <div style="margin: 16px 0;">
                <p style="font-weight: 600;">Agenda:</p>
                <ul style="margin: 8px 0; padding-left: 20px;">{agenda_items}</ul>
            </div>
            '''
        
        subject = f"{'⏰ Reminder: ' if reminder_type == 'reminder' else '📅 '}Meeting: {meeting['title']}"
        
        html_content = f'''
        <div style="font-family: 'Manrope', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: linear-gradient(135deg, #1a4480 0%, #0d2240 100%); padding: 24px; border-radius: 12px 12px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 24px;">Global Council of Nations</h1>
            </div>
            
            <div style="background: white; padding: 24px; border: 1px solid #e5e7eb; border-top: none;">
                <h2 style="color: #1a4480; margin: 0 0 16px 0;">{meeting['title']}</h2>
                
                <div style="background: #fef3c7; padding: 16px; border-radius: 8px; margin-bottom: 16px;">
                    <p style="margin: 0; font-size: 18px; font-weight: 600; color: #92400e;">
                        📅 {local_time.get('formatted', meeting['scheduled_time'])}
                    </p>
                    <p style="margin: 4px 0 0 0; color: #b45309; font-size: 14px;">
                        Your local time ({local_time.get('timezone_abbr', user_tz)})
                    </p>
                </div>
                
                <p style="color: #4b5563;"><strong>Duration:</strong> {meeting.get('duration_minutes', 60)} minutes</p>
                <p style="color: #4b5563;"><strong>Council Room:</strong> {meeting.get('room_title', 'N/A')}</p>
                
                {meeting_link_html}
                {agenda_html}
                
                <div style="margin-top: 24px; padding-top: 16px; border-top: 1px solid #e5e7eb;">
                    <a href="https://gcn-leaders-1.preview.emergentagent.com/council-rooms/{meeting['room_id']}" 
                       style="display: inline-block; background: #1a4480; color: white; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 600;">
                        Open Council Room
                    </a>
                </div>
            </div>
            
            <div style="background: #f9fafb; padding: 16px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
                <p style="margin: 0; color: #6b7280; font-size: 12px;">
                    You're receiving this because you're a member of this Council Room.
                </p>
            </div>
        </div>
        '''
        
        resend.Emails.send({
            "from": "GCN <noreply@updates.emergent.sh>",
            "to": user["email"],
            "subject": subject,
            "html": html_content
        })
        
        logger.info(f"Meeting reminder email sent to {user['email']}")
        
    except Exception as e:
        logger.error(f"Failed to send meeting reminder email: {e}")


async def schedule_meeting_reminders(meeting: dict):
    """Schedule reminder notifications and emails for a meeting"""
    meeting_time = datetime.fromisoformat(meeting["scheduled_time"].replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    
    # Calculate reminder times
    reminder_times = [
        {"delta": timedelta(days=1), "label": "1 day before"},
        {"delta": timedelta(hours=1), "label": "1 hour before"},
        {"delta": timedelta(minutes=15), "label": "15 minutes before"},
    ]
    
    # Get all attendees
    attendee_ids = [a["user_id"] for a in meeting.get("attendees", [])]
    attendees = await db.users.find(
        {"id": {"$in": attendee_ids}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1, "timezone": 1}
    ).to_list(100)
    
    for reminder in reminder_times:
        reminder_time = meeting_time - reminder["delta"]
        
        if reminder_time > now:
            # Store reminder for background processing
            reminder_doc = {
                "id": str(uuid.uuid4()),
                "meeting_id": meeting["id"],
                "room_id": meeting["room_id"],
                "meeting_title": meeting["title"],
                "scheduled_send_time": reminder_time.isoformat(),
                "reminder_label": reminder["label"],
                "attendee_ids": attendee_ids,
                "status": "pending",
                "created_at": now.isoformat()
            }
            await db.meeting_reminders.insert_one(reminder_doc)


@router.get("/timezones")
async def get_timezones():
    """Get list of common timezones"""
    return {"timezones": COMMON_TIMEZONES}


@router.get("/meeting-platforms")
async def get_meeting_platforms():
    """Get list of supported meeting platforms"""
    return {"platforms": MEETING_PLATFORMS}


@router.post("/council-rooms/{room_id}/meetings/schedule")
async def schedule_meeting(
    room_id: str,
    meeting_data: dict,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Schedule a new meeting with enhanced features"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "title": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check permissions
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can schedule meetings")
    
    meeting_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Build attendees list with RSVP status
    attendees = []
    for m in room.get("members", []):
        attendees.append({
            "user_id": m["user_id"],
            "status": "pending",  # pending, accepted, declined, tentative
            "responded_at": None
        })
    
    meeting = {
        "id": meeting_id,
        "room_id": room_id,
        "room_title": room.get("title"),
        "title": meeting_data.get("title"),
        "description": meeting_data.get("description", ""),
        "meeting_type": meeting_data.get("meeting_type", "discussion"),
        "platform": meeting_data.get("platform", "zoom"),
        "meeting_link": meeting_data.get("meeting_link", ""),
        "meeting_password": meeting_data.get("meeting_password", ""),
        "scheduled_time": meeting_data.get("scheduled_time"),
        "duration_minutes": meeting_data.get("duration_minutes", 60),
        "organizer_timezone": meeting_data.get("timezone", "UTC"),
        "location": meeting_data.get("location", "Virtual"),
        "agenda": meeting_data.get("agenda", []),
        "attendees": attendees,
        "organizer_id": current_user["id"],
        "organizer_name": current_user["full_name"],
        "status": "scheduled",
        "reminders_enabled": meeting_data.get("reminders_enabled", True),
        "send_email_invites": meeting_data.get("send_email_invites", True),
        "notes": "",
        "recording_link": "",
        "action_items": [],
        "created_at": now
    }
    
    await db.council_room_meetings.insert_one(meeting)
    
    # Schedule reminders
    if meeting["reminders_enabled"]:
        background_tasks.add_task(schedule_meeting_reminders, meeting)
    
    # Send email invitations
    if meeting["send_email_invites"]:
        attendee_ids = [a["user_id"] for a in attendees]
        attendee_users = await db.users.find(
            {"id": {"$in": attendee_ids}},
            {"_id": 0, "id": 1, "email": 1, "full_name": 1, "timezone": 1}
        ).to_list(100)
        
        for user in attendee_users:
            background_tasks.add_task(send_meeting_reminder_email, meeting, user, "invite")
    
    # Create in-app notifications
    for attendee in attendees:
        if attendee["user_id"] != current_user["id"]:
            await create_notification(
                user_id=attendee["user_id"],
                notif_type="meeting_invite",
                title=f"Meeting: {meeting['title']}",
                message=f"{current_user['full_name']} invited you to a meeting",
                link=f"/council-rooms/{room_id}?tab=meetings&meeting={meeting_id}"
            )
    
    return {k: v for k, v in meeting.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/meetings/upcoming")
async def get_upcoming_meetings(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get upcoming meetings with local time conversion"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    now = datetime.now(timezone.utc).isoformat()
    
    meetings = await db.council_room_meetings.find(
        {
            "room_id": room_id,
            "status": "scheduled",
            "scheduled_time": {"$gte": now}
        },
        {"_id": 0}
    ).sort("scheduled_time", 1).to_list(20)
    
    # Get user's timezone preference
    user_tz = current_user.get("timezone", "UTC")
    
    # Add local time conversion for each meeting
    for meeting in meetings:
        meeting["local_time"] = convert_to_timezone(meeting["scheduled_time"], user_tz)
        
        # Get attendee details
        attendee_ids = [a["user_id"] for a in meeting.get("attendees", [])]
        attendees = await db.users.find(
            {"id": {"$in": attendee_ids}},
            {"_id": 0, "id": 1, "full_name": 1, "timezone": 1}
        ).to_list(100)
        
        # Add local time for each attendee
        meeting["attendees_with_times"] = []
        for attendee in attendees:
            att_tz = attendee.get("timezone", "UTC")
            meeting["attendees_with_times"].append({
                "user_id": attendee["id"],
                "name": attendee["full_name"],
                "timezone": att_tz,
                "local_time": convert_to_timezone(meeting["scheduled_time"], att_tz)
            })
    
    return {"meetings": meetings, "user_timezone": user_tz}


@router.patch("/council-rooms/{room_id}/meetings/{meeting_id}/rsvp")
async def update_rsvp(
    room_id: str,
    meeting_id: str,
    rsvp_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update RSVP status for a meeting"""
    meeting = await db.council_room_meetings.find_one({"id": meeting_id})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    status = rsvp_data.get("status", "accepted")  # accepted, declined, tentative
    now = datetime.now(timezone.utc).isoformat()
    
    # Update attendee status
    await db.council_room_meetings.update_one(
        {"id": meeting_id, "attendees.user_id": current_user["id"]},
        {"$set": {
            "attendees.$.status": status,
            "attendees.$.responded_at": now
        }}
    )
    
    # Notify organizer
    if meeting["organizer_id"] != current_user["id"]:
        status_text = {"accepted": "accepted", "declined": "declined", "tentative": "is tentative for"}
        await create_notification(
            user_id=meeting["organizer_id"],
            notif_type="meeting_rsvp",
            title=f"Meeting RSVP: {meeting['title']}",
            message=f"{current_user['full_name']} {status_text.get(status, status)} your meeting",
            link=f"/council-rooms/{room_id}?tab=meetings&meeting={meeting_id}"
        )
    
    return {"message": f"RSVP updated to {status}"}


@router.post("/council-rooms/{room_id}/meetings/{meeting_id}/send-reminder")
async def send_manual_reminder(
    room_id: str,
    meeting_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Manually send reminder to all attendees"""
    meeting = await db.council_room_meetings.find_one({"id": meeting_id}, {"_id": 0})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    # Only organizer or leader can send reminders
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    if meeting["organizer_id"] != current_user["id"] and (not member or member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Only organizer or leader can send reminders")
    
    # Get attendees
    attendee_ids = [a["user_id"] for a in meeting.get("attendees", [])]
    attendees = await db.users.find(
        {"id": {"$in": attendee_ids}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1, "timezone": 1}
    ).to_list(100)
    
    # Send emails and notifications
    for user in attendees:
        background_tasks.add_task(send_meeting_reminder_email, meeting, user, "reminder")
        
        await create_notification(
            user_id=user["id"],
            notif_type="meeting_reminder",
            title=f"⏰ Reminder: {meeting['title']}",
            message=f"Meeting starting soon",
            link=f"/council-rooms/{room_id}?tab=meetings&meeting={meeting_id}"
        )
    
    return {"message": f"Reminder sent to {len(attendees)} attendees"}


@router.patch("/council-rooms/{room_id}/meetings/{meeting_id}")
async def update_meeting(
    room_id: str,
    meeting_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update meeting details"""
    meeting = await db.council_room_meetings.find_one({"id": meeting_id})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    # Only organizer or leader can update
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    if meeting["organizer_id"] != current_user["id"] and (not member or member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Only organizer or leader can update meeting")
    
    allowed_fields = [
        "title", "description", "platform", "meeting_link", "meeting_password",
        "scheduled_time", "duration_minutes", "location", "agenda", "status",
        "notes", "recording_link", "action_items"
    ]
    
    update_fields = {k: v for k, v in update_data.items() if k in allowed_fields}
    
    if update_fields:
        await db.council_room_meetings.update_one(
            {"id": meeting_id},
            {"$set": update_fields}
        )
    
    return {"message": "Meeting updated"}


@router.delete("/council-rooms/{room_id}/meetings/{meeting_id}")
async def cancel_meeting(
    room_id: str,
    meeting_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a meeting and notify attendees"""
    meeting = await db.council_room_meetings.find_one({"id": meeting_id}, {"_id": 0})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    # Only organizer or leader can cancel
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    if meeting["organizer_id"] != current_user["id"] and (not member or member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Only organizer or leader can cancel meeting")
    
    # Update status to cancelled
    await db.council_room_meetings.update_one(
        {"id": meeting_id},
        {"$set": {"status": "cancelled"}}
    )
    
    # Delete pending reminders
    await db.meeting_reminders.delete_many({"meeting_id": meeting_id, "status": "pending"})
    
    # Notify attendees
    for attendee in meeting.get("attendees", []):
        if attendee["user_id"] != current_user["id"]:
            await create_notification(
                user_id=attendee["user_id"],
                notif_type="meeting_cancelled",
                title=f"Meeting Cancelled: {meeting['title']}",
                message=f"{current_user['full_name']} cancelled the meeting",
                link=f"/council-rooms/{room_id}"
            )
    
    return {"message": "Meeting cancelled"}


# Background task to process meeting reminders
async def process_pending_reminders():
    """Process and send pending meeting reminders (run periodically)"""
    now = datetime.now(timezone.utc).isoformat()
    
    pending_reminders = await db.meeting_reminders.find(
        {
            "status": "pending",
            "scheduled_send_time": {"$lte": now}
        }
    ).to_list(100)
    
    for reminder in pending_reminders:
        try:
            meeting = await db.council_room_meetings.find_one(
                {"id": reminder["meeting_id"]},
                {"_id": 0}
            )
            
            if not meeting or meeting["status"] != "scheduled":
                await db.meeting_reminders.update_one(
                    {"id": reminder["id"]},
                    {"$set": {"status": "skipped"}}
                )
                continue
            
            # Get attendees
            attendees = await db.users.find(
                {"id": {"$in": reminder["attendee_ids"]}},
                {"_id": 0, "id": 1, "email": 1, "full_name": 1, "timezone": 1}
            ).to_list(100)
            
            # Send reminders
            for user in attendees:
                await send_meeting_reminder_email(meeting, user, "reminder")
                await create_notification(
                    user_id=user["id"],
                    notif_type="meeting_reminder",
                    title=f"⏰ {reminder['reminder_label']}: {meeting['title']}",
                    message=f"Meeting starting {reminder['reminder_label']}",
                    link=f"/council-rooms/{meeting['room_id']}?tab=meetings&meeting={meeting['id']}"
                )
            
            await db.meeting_reminders.update_one(
                {"id": reminder["id"]},
                {"$set": {"status": "sent", "sent_at": now}}
            )
            
        except Exception as e:
            logger.error(f"Failed to process reminder {reminder['id']}: {e}")
            await db.meeting_reminders.update_one(
                {"id": reminder["id"]},
                {"$set": {"status": "failed", "error": str(e)}}
            )
