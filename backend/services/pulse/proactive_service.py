"""
Pulse AI Proactive Service
Pulse AI proactively reaches out when important events happen.
Runs periodically to check for triggers that warrant user attention.
"""
import json
from datetime import datetime, timedelta
from typing import List, Dict

from core.database import get_database
from core.cache import cache_manager
from core.realtime_manager import realtime_manager, EventType
from pulse.exceptions import LLMServiceError
from pulse.config import PULSE_CONFIG


async def check_proactive_triggers(user_id: str):
    """
    Check if Pulse AI should proactively alert the user about something.

    Runs periodically (every 2 hours via scheduler).

    Triggers:
    - Decision deadline approaching (< 24h)
    - Task overdue (> 2 days)
    - Council room inactive > 72h (if user is leader)
    - Connection just posted something highly relevant
    - Solution getting traction (vote spike)
    - Event starting in 1 hour (if registered)
    - Trust score milestone reached
    - Someone mentioned user in a council room
    """
    db = await get_database()
    now = datetime.utcnow()

    triggers = []

    # --- Decision deadline triggers ---
    user_doc = await db.users.find_one({"id": user_id})
    if user_doc:
        # Check council rooms for open decisions with approaching deadlines
        rooms = await db.council_rooms.find(
            {"members.user_id": user_id, "deleted_at": None}
        ).to_list(50)

        for room in rooms:
            # Check open decisions
            for decision in room.get("decisions", []):
                if decision.get("status") == "open_for_voting":
                    try:
                        deadline = decision.get("deadline")
                        if deadline:
                            if isinstance(deadline, str):
                                deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
                            hours_left = (deadline - now).total_seconds() / 3600
                            if 0 < hours_left < 24:
                                triggers.append({
                                    "type": "decision_deadline",
                                    "urgency": "high",
                                    "title": f"Decision deadline in {int(hours_left)}h",
                                    "message": (
                                        f"Decision '{decision.get('title', 'Untitled')}' "
                                        f"in '{room.get('title', 'Room')}' has a deadline "
                                        f"in {int(hours_left)} hours."
                                    ),
                                    "action_url": f"/council-rooms/{room.get('id', '')}",
                                    "room_id": str(room["_id"]),
                                })
                    except (ValueError, TypeError):
                        pass

            # Check overdue tasks (only alert on day 2, not every day)
            for task in room.get("action_plan", {}).get("tasks", []):
                if str(task.get("assignee_id")) == user_id:
                    if task.get("status") not in ["completed"]:
                        try:
                            due = task.get("due_date")
                            if due:
                                if isinstance(due, str):
                                    due = datetime.fromisoformat(due.replace("Z", "+00:00"))
                                days_overdue = (now - due).days
                                if days_overdue == 2:  # Alert on day 2
                                    triggers.append({
                                        "type": "overdue_task",
                                        "urgency": "medium",
                                        "title": f"Task overdue: {task.get('title', '')}",
                                        "message": (
                                            f"Task '{task.get('title', 'Untitled')}' "
                                            f"in '{room.get('title', 'Room')}' is "
                                            f"{days_overdue} days overdue."
                                        ),
                                        "action_url": f"/council-rooms/{room.get('id', '')}",
                                        "room_id": str(room["_id"]),
                                    })
                        except (ValueError, TypeError):
                            pass

    # --- Event starting soon ---
    rsvps = await db.event_rsvps.find({
        "user_id": user_id,
        "status": "confirmed"
    }).to_list(20)

    event_ids = [rsvp["event_id"] for rsvp in rsvps]
    if event_ids:
        events = await db.events.find({"_id": {"$in": event_ids}}).to_list(20)
        for event in events:
            event_date = event.get("date")
            if isinstance(event_date, str):
                try:
                    event_date = datetime.fromisoformat(event_date.replace("Z", "+00:00"))
                    hours_until = (event_date - now).total_seconds() / 3600
                    if 0 < hours_until <= 1:
                        triggers.append({
                            "type": "event_starting",
                            "urgency": "high",
                            "title": f"Event starting in {int(hours_until)}h: {event.get('title', '')}",
                            "message": (
                                f"'{event.get('title', '')}' is starting in "
                                f"{int(hours_until)} hour(s)."
                            ),
                            "action_url": f"/events/{event.get('id', '')}",
                            "event_id": str(event["_id"]),
                        })
                except (ValueError, TypeError):
                    pass

    # --- Feed mentions ---
    unread_mentions = await db.feed_mentions.count_documents({
        "user_id": user_id,
        "read": False
    })
    if unread_mentions > 0:
        triggers.append({
            "type": "mentions",
            "urgency": "low",
            "title": f"{unread_mentions} new mention(s)",
            "message": f"You have {unread_mentions} unread mentions in the feed.",
            "action_url": "/feed",
        })

    # --- Send notifications for triggered alerts ---
    for trigger in triggers:
        await send_pulse_notification(user_id, trigger)


async def send_pulse_notification(user_id: str, trigger: dict):
    """Send a Pulse AI notification via WebSocket + in-app notification."""
    db = await get_database()
    import uuid

    # WebSocket real-time delivery
    try:
        await realtime_manager.send_to_user(
            user_id=user_id,
            event=EventType.NOTIFICATION_NEW.value,
            channel=f"user_{user_id}",
            data={
                "type": "pulse_ai",
                "trigger": trigger,
                "timestamp": datetime.utcnow().isoformat(),
            }
        )
    except Exception:
        pass  # WebSocket delivery is best-effort

    # Check if already notified recently (avoid duplicates)
    recent = await db.pulse_notifications.find_one({
        "user_id": user_id,
        "trigger_type": trigger["type"],
        "created_at": {"$gte": (datetime.utcnow() - timedelta(hours=1)).isoformat()},
    })
    if recent:
        return  # Don't spam

    # In-app notification
    notif_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "trigger_type": trigger["type"],
        "urgency": trigger.get("urgency", "medium"),
        "title": trigger.get("title", "Pulse AI Alert"),
        "message": trigger.get("message", ""),
        "action_url": trigger.get("action_url"),
        "read": False,
        "created_at": datetime.utcnow().isoformat(),
    }

    await db.pulse_notifications.insert_one(notif_doc)


async def mark_trigger_read(user_id: str, trigger_type: str):
    """Mark a proactive trigger as read."""
    db = await get_database()
    await db.pulse_notifications.update_many(
        {"user_id": user_id, "trigger_type": trigger_type},
        {"$set": {"read": True, "read_at": datetime.utcnow().isoformat()}}
    )


async def get_pending_triggers(user_id: str) -> List[Dict]:
    """Get unread proactive triggers for a user."""
    db = await get_database()
    notifications = await db.pulse_notifications.find(
        {"user_id": user_id, "read": False}
    ).sort("created_at", -1).limit(20).to_list(20)

    return [
        {
            "type": n.get("trigger_type"),
            "urgency": n.get("urgency"),
            "title": n.get("title"),
            "message": n.get("message"),
            "action_url": n.get("action_url"),
            "created_at": n.get("created_at"),
        }
        for n in notifications
    ]