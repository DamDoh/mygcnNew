"""
Event Reminder Scheduler for GCN
Background task that checks for upcoming events and sends reminder emails and push notifications
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List

from core.database import db
from core.email_service import send_event_reminder
from core.intelligent_push_scheduler import intelligent_push_scheduler, NotificationPriority

logger = logging.getLogger(__name__)

# Track sent reminders to avoid duplicates
REMINDER_CHECK_INTERVAL = 300  # Check every 5 minutes


async def get_events_needing_reminders(hours_before: int) -> List[dict]:
    """
    Get events that need reminders sent.
    Returns events starting within the specified hours window.
    """
    now = datetime.now(timezone.utc)
    target_time = now + timedelta(hours=hours_before)
    
    # Allow 10-minute window around the target time
    window_start = target_time - timedelta(minutes=10)
    window_end = target_time + timedelta(minutes=10)
    
    events = await db.events.find({
        "starts_at": {
            "$gte": window_start.isoformat(),
            "$lte": window_end.isoformat()
        }
    }, {"_id": 0}).to_list(100)
    
    return events


async def get_tickets_for_event(event_id: str) -> List[dict]:
    """Get all valid tickets for an event"""
    tickets = await db.tickets.find({
        "event_id": event_id,
        "status": "valid"
    }, {"_id": 0}).to_list(1000)
    
    return tickets


async def has_reminder_been_sent(ticket_id: str, reminder_type: str) -> bool:
    """Check if a reminder has already been sent for this ticket"""
    existing = await db.email_reminders.find_one({
        "ticket_id": ticket_id,
        "reminder_type": reminder_type
    })
    return existing is not None


async def mark_reminder_sent(ticket_id: str, event_id: str, user_id: str, reminder_type: str):
    """Mark a reminder as sent"""
    await db.email_reminders.insert_one({
        "ticket_id": ticket_id,
        "event_id": event_id,
        "user_id": user_id,
        "reminder_type": reminder_type,
        "sent_at": datetime.now(timezone.utc).isoformat()
    })


async def send_push_reminder(user_id: str, event: dict, reminder_type: str):
    """Send push notification reminder via intelligent scheduler"""
    try:
        # Initialize scheduler db if needed
        if intelligent_push_scheduler.db is None:
            intelligent_push_scheduler.db = db
        
        # Build notification
        if reminder_type == "24h":
            title = "Event Tomorrow"
            # Format event time
            try:
                start_dt = datetime.fromisoformat(event["starts_at"].replace('Z', '+00:00'))
                time_str = start_dt.strftime("%I:%M %p")
                body = f"\"{event['title']}\" is tomorrow at {time_str}"
            except:
                body = f"\"{event['title']}\" is tomorrow"
        else:  # 1h
            title = "Event Starting Soon"
            try:
                start_dt = datetime.fromisoformat(event["starts_at"].replace('Z', '+00:00'))
                time_str = start_dt.strftime("%I:%M %p")
                body = f"\"{event['title']}\" starts in 1 hour at {time_str}"
            except:
                body = f"\"{event['title']}\" starts soon"
        
        data = {
            "type": "event_reminder",
            "event_id": event["id"],
            "reminder_type": reminder_type,
            "event_start": event["starts_at"]
        }
        
        success = await intelligent_push_scheduler.schedule_notification(
            user_id=user_id,
            title=title,
            body=body,
            notification_type="event_reminder",
            priority=NotificationPriority.HIGH,
            data=data,
            tag=f"event-{event['id']}-reminder-{reminder_type}",
            thread_id=f"event-{event['id']}",
            require_interaction=False,
            renotify=False
        )
        
        return success
        
    except Exception as e:
        logger.error(f"Error sending push reminder to user {user_id}: {e}")
        return False


async def send_reminders_for_event(event: dict, reminder_type: str):
    """Send reminders to all ticket holders for an event (email + push)"""
    
    event_id = event["id"]
    tickets = await get_tickets_for_event(event_id)
    
    if not tickets:
        logger.info(f"No tickets found for event {event_id}")
        return
    
    logger.info(f"Processing {len(tickets)} tickets for event '{event['title']}' ({reminder_type} reminder)")
    
    sent_count = 0
    skip_count = 0
    error_count = 0
    
    for ticket in tickets:
        ticket_id = ticket["id"]
        user_id = ticket.get("user_id")
        
        if not user_id:
            continue
        
        # Check if reminder already sent
        if await has_reminder_been_sent(ticket_id, reminder_type):
            skip_count += 1
            continue
        
        # Get user details with reminder preferences
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user or not user.get("email"):
            skip_count += 1
            continue
        
        # Check user reminder preferences
        if not user.get("event_reminders_enabled", True):
            skip_count += 1
            logger.debug(f"User {user_id} has event reminders disabled, skipping")
            continue
        
        # Check specific reminder type preference
        if reminder_type == "24h" and not user.get("reminder_24h_enabled", True):
            skip_count += 1
            logger.debug(f"User {user_id} has 24h reminders disabled, skipping")
            continue
        
        if reminder_type == "1h" and not user.get("reminder_1h_enabled", True):
            skip_count += 1
            logger.debug(f"User {user_id} has 1h reminders disabled, skipping")
            continue
        
        # Check channel preferences
        email_sent = False
        push_sent = False
        
        # Send email if enabled
        if user.get("reminder_email_enabled", True):
            try:
                # Fetch event schedule details for richer reminders
                event_with_schedule = await db.events.find_one({"id": event_id}, {"_id": 0})
                schedule_data = {
                    "sessions": event_with_schedule.get("sessions", []) if event_with_schedule else [],
                    "activities": event_with_schedule.get("activities", []) if event_with_schedule else [],
                }
                
                result = await send_event_reminder(
                    user_email=user["email"],
                    user_name=user.get("full_name", "Leader"),
                    event=event,
                    ticket=ticket,
                    reminder_type=reminder_type,
                    schedule_data=schedule_data
                )
                
                if result.get("status") == "success":
                    email_sent = True
                else:
                    logger.error(f"Failed to send email reminder to {user['email']}: {result.get('error')}")
            except Exception as e:
                logger.error(f"Error sending email reminder: {e}")
        
        # Send push if enabled
        if user.get("reminder_push_enabled", True):
            push_sent = await send_push_reminder(user_id, event, reminder_type)
        
        # Mark as sent if either channel succeeded
        if email_sent or push_sent:
            await mark_reminder_sent(ticket_id, event_id, user_id, reminder_type)
            sent_count += 1
        else:
            error_count += 1
            logger.error(f"Failed to send any reminder to user {user_id} for event {event_id}")
    
    logger.info(f"Reminder results for '{event['title']}': sent={sent_count}, skipped={skip_count}, errors={error_count}")


async def process_reminders():
    """Main reminder processing function"""
    
    # Process 24-hour reminders
    events_24h = await get_events_needing_reminders(24)
    for event in events_24h:
        await send_reminders_for_event(event, "24h")
    
    # Process 1-hour reminders
    events_1h = await get_events_needing_reminders(1)
    for event in events_1h:
        await send_reminders_for_event(event, "1h")


async def reminder_scheduler_loop():
    """Background loop that continuously checks for reminders to send"""
    
    logger.info("Event reminder scheduler started")
    
    # Wait a bit before starting to let the server initialize
    await asyncio.sleep(10)
    
    while True:
        try:
            await process_reminders()
        except Exception as e:
            logger.error(f"Error in reminder scheduler: {str(e)}")
        
        # Wait before next check
        await asyncio.sleep(REMINDER_CHECK_INTERVAL)


def start_reminder_scheduler():
    """Start the reminder scheduler as a background task"""
    asyncio.create_task(reminder_scheduler_loop())
    logger.info("Reminder scheduler background task created")
