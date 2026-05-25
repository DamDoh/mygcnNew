"""
Monthly Impact Report Scheduler for GCN
Background task that checks for council rooms needing monthly impact reports
and automatically sends them to all members.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional
import calendar

from core.database import db
from core.email_templates import (
    get_impact_report_email_template,
    get_reminder_email_template
)

logger = logging.getLogger(__name__)

# Check every hour for rooms needing monthly reports
IMPACT_REPORT_CHECK_INTERVAL = 3600  # 1 hour


async def get_rooms_needing_reports() -> List[dict]:
    """
    Get council rooms that need their monthly impact report sent.
    Checks if:
    1. Room has auto_impact_reports enabled
    2. It's the configured day of month (or snoozed day if active)
    3. Report hasn't been sent this month yet
    """
    now = datetime.now(timezone.utc)
    current_day = now.day
    current_month = now.month
    current_year = now.year
    
    # Get last day of current month
    _, last_day_of_month = calendar.monthrange(current_year, current_month)
    
    # Find rooms with auto-send enabled
    rooms = await db.council_rooms.find({
        "digest_config.auto_impact_reports": True
    }, {"_id": 0}).to_list(100)
    
    rooms_to_send = []
    
    for room in rooms:
        config = room.get("digest_config", {})
        send_day = config.get("impact_report_day", 1)  # Default to 1st of month
        
        # Check for active snooze
        snooze = await db.impact_report_snoozes.find_one({
            "room_id": room["id"],
            "month": current_month,
            "year": current_year
        })
        
        if snooze:
            # Use snoozed day instead
            send_day = snooze.get("snoozed_to_day", send_day)
            logger.info(f"Room {room['id']} is snoozed to day {send_day}")
        
        # Adjust if send_day > days in current month
        actual_send_day = min(send_day, last_day_of_month)
        
        # Check if today is the send day
        if current_day != actual_send_day:
            continue
        
        # Check if we already sent this month
        month_start = datetime(current_year, current_month, 1, tzinfo=timezone.utc)
        
        last_report = await db.impact_report_logs.find_one({
            "room_id": room["id"],
            "sent_at": {"$gte": month_start.isoformat()}
        })
        
        if last_report:
            # Already sent this month
            continue
        
        rooms_to_send.append(room)
    
    return rooms_to_send


async def generate_impact_report_data(room_id: str, days: int = 30) -> Optional[dict]:
    """Generate impact report data for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        return None
    
    now = datetime.now(timezone.utc)
    period_start = now - timedelta(days=days)
    
    # Calculate period string
    report_period = f"{period_start.strftime('%B %d')} - {now.strftime('%B %d, %Y')}"
    
    # Get metrics
    metrics = room.get("impact_metrics", {})
    
    # Count messages in period
    messages = room.get("messages", [])
    recent_messages = [
        m for m in messages 
        if m.get("created_at") and datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")) > period_start
    ]
    
    # Count tasks completed
    tasks_completed = 0
    if room.get("action_plan") and room["action_plan"].get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("completed"):
                    tasks_completed += 1
    
    # Get decisions resolved
    decisions = room.get("decisions", [])
    resolved_decisions = [
        d for d in decisions
        if d.get("status") == "resolved"
    ]
    
    # Calculate contributor scores
    contributor_scores = {}
    for msg in recent_messages:
        name = msg.get("user_name", "Unknown")
        contributor_scores[name] = contributor_scores.get(name, 0) + 10
    
    top_contributors = sorted(
        [{"name": k, "score": v, "contribution": f"{v // 10} messages"} for k, v in contributor_scores.items()],
        key=lambda x: x["score"],
        reverse=True
    )[:5]
    
    # Generate achievements
    achievements = []
    if tasks_completed > 0:
        achievements.append({
            "emoji": "✅",
            "title": f"{tasks_completed} Tasks Completed",
            "description": "Team delivered on key action items"
        })
    if len(resolved_decisions) > 0:
        achievements.append({
            "emoji": "⚖️",
            "title": f"{len(resolved_decisions)} Decisions Reached",
            "description": "Consensus achieved on critical matters"
        })
    if len(recent_messages) > 50:
        achievements.append({
            "emoji": "💬",
            "title": "Active Engagement",
            "description": f"{len(recent_messages)} messages exchanged this period"
        })
    if metrics.get("funds_mobilized", 0) > 0:
        achievements.append({
            "emoji": "💰",
            "title": f"${metrics['funds_mobilized']:,} Mobilized",
            "description": "Resources secured for initiatives"
        })
    
    # Generate next steps from pending tasks
    next_steps = []
    if room.get("action_plan") and room["action_plan"].get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if not task.get("completed"):
                    next_steps.append(task.get("title", "Pending task"))
                    if len(next_steps) >= 5:
                        break
            if len(next_steps) >= 5:
                break
    
    # Get upcoming meetings
    upcoming_meetings = await db.council_room_meetings.find({
        "room_id": room_id,
        "status": "scheduled",
        "scheduled_time": {"$gte": now.isoformat()}
    }).sort("scheduled_time", 1).limit(3).to_list(3)
    
    for meeting in upcoming_meetings:
        next_steps.append(f"📅 {meeting.get('title', 'Scheduled meeting')}")
    
    enhanced_metrics = {
        "people_reached": metrics.get("people_reached", len(room.get("members", [])) * 10),
        "tasks_completed": tasks_completed,
        "decisions_made": len(resolved_decisions),
        "funds_mobilized": metrics.get("funds_mobilized", 0)
    }
    
    return {
        "room_id": room_id,
        "room_title": room.get("title", "Council Room"),
        "report_period": report_period,
        "metrics": enhanced_metrics,
        "achievements": achievements,
        "contributors": top_contributors,
        "decisions": [
            {"title": d.get("title", ""), "result": d.get("result", "Approved")}
            for d in resolved_decisions[:5]
        ],
        "next_steps": next_steps,
        "member_ids": [m["user_id"] for m in room.get("members", [])]
    }


def get_impact_report_html(
    room_title: str,
    report_period: str,
    metrics: dict,
    achievements: list,
    contributors: list,
    decisions: list,
    next_steps: list,
    custom_note: str = ""
) -> str:
    """
    Generate HTML for monthly impact report email.
    Delegates to email_templates module for cleaner code organization.
    """
    return get_impact_report_email_template(
        room_title=room_title,
        report_period=report_period,
        metrics=metrics,
        achievements=achievements,
        contributors=contributors,
        decisions=decisions,
        next_steps=next_steps,
        custom_note=custom_note
    )


async def send_impact_report_email(user: dict, report_data: dict, custom_note: str = "") -> bool:
    """Send impact report email to a user via Resend"""
    import os
    RESEND_API_KEY = os.environ.get("RESEND_API_KEY")
    
    if not RESEND_API_KEY:
        logger.warning(f"Resend API key not configured, skipping report for {user.get('email')}")
        return False
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        html = get_impact_report_html(
            room_title=report_data["room_title"],
            report_period=report_data["report_period"],
            metrics=report_data["metrics"],
            achievements=report_data["achievements"],
            contributors=report_data["contributors"],
            decisions=report_data["decisions"],
            next_steps=report_data["next_steps"],
            custom_note=custom_note
        )
        
        resend.Emails.send({
            "from": "GCN <noreply@updates.emergent.sh>",
            "to": user["email"],
            "subject": f"📊 Monthly Impact Report: {report_data['room_title']}",
            "html": html
        })
        
        logger.info(f"Impact report sent to {user['email']} for room {report_data['room_title']}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send impact report to {user.get('email')}: {e}")
        return False


async def send_reports_for_room(room: dict):
    """Send monthly impact reports to all members of a council room"""
    import uuid
    
    room_id = room["id"]
    room_title = room.get("title", "Council Room")
    
    logger.info(f"Generating monthly impact report for '{room_title}'")
    
    # Generate report data
    report_data = await generate_impact_report_data(room_id)
    if not report_data:
        logger.error(f"Could not generate report data for room {room_id}")
        return
    
    # Get custom note from config
    config = room.get("digest_config", {})
    custom_note = config.get("impact_report_note", "")
    
    # Get all members
    member_ids = report_data.get("member_ids", [])
    if not member_ids:
        logger.info(f"No members in room {room_id}")
        return
    
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1}
    ).to_list(100)
    
    sent_count = 0
    error_count = 0
    
    for member in members:
        success = await send_impact_report_email(member, report_data, custom_note)
        if success:
            sent_count += 1
            
            # Log the report
            await db.impact_report_logs.insert_one({
                "id": str(uuid.uuid4()),
                "room_id": room_id,
                "user_id": member["id"],
                "user_email": member["email"],
                "report_period": report_data["report_period"],
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "auto_sent": True
            })
        else:
            error_count += 1
    
    logger.info(f"Impact report results for '{room_title}': sent={sent_count}, errors={error_count}")


async def process_impact_reports():
    """Main impact report processing function"""
    
    rooms = await get_rooms_needing_reports()
    
    if not rooms:
        logger.debug("No rooms need impact reports today")
        return
    
    logger.info(f"Found {len(rooms)} rooms needing monthly impact reports")
    
    for room in rooms:
        try:
            await send_reports_for_room(room)
        except Exception as e:
            logger.error(f"Error processing impact report for room {room.get('id')}: {e}")


async def impact_report_scheduler_loop():
    """Background loop that continuously checks for impact reports to send"""
    
    logger.info("Impact report scheduler started")
    
    while True:
        try:
            await process_impact_reports()
            await process_report_reminders()
        except Exception as e:
            logger.error(f"Error in impact report scheduler: {str(e)}")
        
        # Wait before next check
        await asyncio.sleep(IMPACT_REPORT_CHECK_INTERVAL)


# ============== REMINDER SYSTEM ==============

async def get_rooms_needing_reminders() -> List[dict]:
    """
    Get council rooms that need reminder emails sent (3 days before scheduled report).
    """
    now = datetime.now(timezone.utc)
    reminder_date = now + timedelta(days=3)
    reminder_day = reminder_date.day
    reminder_month = reminder_date.month
    reminder_year = reminder_date.year
    
    # Get last day of reminder month
    _, last_day_of_month = calendar.monthrange(reminder_year, reminder_month)
    
    # Find rooms with auto-send enabled
    rooms = await db.council_rooms.find({
        "digest_config.auto_impact_reports": True
    }, {"_id": 0}).to_list(100)
    
    rooms_to_remind = []
    
    for room in rooms:
        config = room.get("digest_config", {})
        send_day = config.get("impact_report_day", 1)
        
        # Adjust if send_day > days in month
        actual_send_day = min(send_day, last_day_of_month)
        
        # Check if reminder is 3 days before the send day
        if reminder_day != actual_send_day:
            continue
        
        # Check if we already sent a reminder this month
        month_start = datetime(reminder_year, reminder_month, 1, tzinfo=timezone.utc)
        
        existing_reminder = await db.impact_report_reminders.find_one({
            "room_id": room["id"],
            "sent_at": {"$gte": month_start.isoformat()}
        })
        
        if existing_reminder:
            continue
        
        rooms_to_remind.append(room)
    
    return rooms_to_remind


def get_reminder_email_html(
    room_title: str,
    send_date: str,
    room_id: str,
    snooze_token: str,
    days_until: int = 3
) -> str:
    """
    Generate HTML for the reminder email with snooze buttons.
    Delegates to email_templates module for cleaner code organization.
    """
    return get_reminder_email_template(
        room_title=room_title,
        send_date=send_date,
        room_id=room_id,
        snooze_token=snooze_token,
        days_until=days_until
    )


async def send_reminder_email(user: dict, room: dict, send_date: str) -> bool:
    """Send reminder email to a leader"""
    import os
    RESEND_API_KEY = os.environ.get("RESEND_API_KEY")
    
    if not RESEND_API_KEY:
        logger.warning(f"Resend API key not configured, skipping reminder for {user.get('email')}")
        return False
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        # Generate a simple token for snooze links (in production, use JWT or similar)
        snooze_token = str(uuid.uuid4())
        
        html = get_reminder_email_html(
            room_title=room.get("title", "Council Room"),
            send_date=send_date,
            room_id=room.get("id", ""),
            snooze_token=snooze_token
        )
        
        resend.Emails.send({
            "from": "GCN <noreply@updates.emergent.sh>",
            "to": user["email"],
            "subject": f"⏰ Impact Report in 3 Days: {room.get('title', 'Council Room')}",
            "html": html
        })
        
        logger.info(f"Reminder sent to {user['email']} for room {room.get('title')}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send reminder to {user.get('email')}: {e}")
        return False


async def send_reminders_for_room(room: dict):
    """Send reminder emails to all leaders of a council room"""
    import uuid
    
    room_id = room["id"]
    room_title = room.get("title", "Council Room")
    config = room.get("digest_config", {})
    send_day = config.get("impact_report_day", 1)
    
    # Calculate the actual send date
    now = datetime.now(timezone.utc)
    send_date = now + timedelta(days=3)
    _, last_day = calendar.monthrange(send_date.year, send_date.month)
    actual_day = min(send_day, last_day)
    send_date_str = send_date.replace(day=actual_day).strftime("%B %d, %Y")
    
    logger.info(f"Sending reminders for '{room_title}' (report on {send_date_str})")
    
    # Get leaders and facilitators only
    members = room.get("members", [])
    leader_ids = [m["user_id"] for m in members if m.get("role") in ["leader", "facilitator"]]
    
    if not leader_ids:
        logger.info(f"No leaders in room {room_id}")
        return
    
    leaders = await db.users.find(
        {"id": {"$in": leader_ids}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1}
    ).to_list(100)
    
    sent_count = 0
    
    for leader in leaders:
        success = await send_reminder_email(leader, room, send_date_str)
        if success:
            sent_count += 1
    
    # Log the reminder
    await db.impact_report_reminders.insert_one({
        "id": str(uuid.uuid4()),
        "room_id": room_id,
        "sent_to_count": sent_count,
        "send_date": send_date_str,
        "sent_at": datetime.now(timezone.utc).isoformat()
    })
    
    logger.info(f"Reminder results for '{room_title}': sent to {sent_count} leaders")


async def process_report_reminders():
    """Main reminder processing function"""
    
    rooms = await get_rooms_needing_reminders()
    
    if not rooms:
        logger.debug("No rooms need reminders today")
        return
    
    logger.info(f"Found {len(rooms)} rooms needing impact report reminders")
    
    for room in rooms:
        try:
            await send_reminders_for_room(room)
        except Exception as e:
            logger.error(f"Error sending reminder for room {room.get('id')}: {e}")


def start_impact_report_scheduler():
    """Start the impact report scheduler as a background task"""
    asyncio.create_task(impact_report_scheduler_loop())
    logger.info("Impact report scheduler background task created")
