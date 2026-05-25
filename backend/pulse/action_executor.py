"""
Pulse AI Action Executor
Handles autonomous actions with full audit trail.
Every action is logged, reversible, and requires explicit user confirmation.
"""
import json
from datetime import datetime
from typing import Dict, Any, Optional

from core.database import get_database
from core.cache import cache_manager

# Actions that can be reversed
REVERSIBLE_ACTIONS = {
    "create_task", "update_commitment", "send_room_message",
    "schedule_meeting", "add_to_calendar", "create_reminder",
    "send_message",
}

# Mapping of action types to their execution functions
AUTONOMOUS_ACTIONS = {}  # Will be populated at runtime


def register_action(action_type: str, handler):
    """Register an action handler."""
    AUTONOMOUS_ACTIONS[action_type] = handler


async def execute_action(
    action_type: str,
    action_params: dict,
    user_id: str,
    draft_preview: str,
    explicit_confirmation: bool,
) -> dict:
    """
    Execute an autonomous action on behalf of user.
    Requires explicit_confirmation=True — never acts without it.
    """
    if not explicit_confirmation:
        return {
            "success": False,
            "error": "Explicit user confirmation required for autonomous actions",
            "requires_confirmation": True,
            "draft_preview": draft_preview,
            "action_type": action_type,
            "action_params": action_params,
        }

    db = await get_database()

    # Log the action first (before execution)
    log_entry = {
        "user_id": user_id,
        "action_type": action_type,
        "action_params": action_params,
        "draft_content": draft_preview,
        "executed_at": datetime.utcnow().isoformat(),
        "status": "executing",
        "reversible": action_type in REVERSIBLE_ACTIONS,
    }

    log_id = (await db.pulse_action_log.insert_one(log_entry)).inserted_id

    try:
        # Get the handler
        handler = AUTONOMOUS_ACTIONS.get(action_type)
        if not handler:
            # Fallback: try to handle common actions directly
            result = await _handle_builtin_action(action_type, action_params, user_id)
        else:
            result = await handler(user_id=user_id, **action_params)

        await db.pulse_action_log.update_one(
            {"_id": log_id},
            {"$set": {"status": "completed", "result": result}}
        )

        # Invalidate relevant caches
        await _invalidate_action_caches(user_id, action_type)

        return {"success": True, "result": result, "log_id": str(log_id)}

    except Exception as e:
        error_msg = str(e)
        await db.pulse_action_log.update_one(
            {"_id": log_id},
            {"$set": {"status": "failed", "error": error_msg}}
        )
        raise


async def _handle_builtin_action(action_type: str, params: dict, user_id: str) -> dict:
    """Handle built-in action types without external handlers."""
    db = await get_database()

    if action_type == "create_task":
        room_id = params.get("room_id")
        task = {
            "id": str(datetime.utcnow().timestamp()),
            "title": params.get("title", "New Task"),
            "description": params.get("description", ""),
            "assignee_id": params.get("assignee_id", user_id),
            "assignee_name": params.get("assignee_name", ""),
            "due_date": params.get("due_date"),
            "priority": params.get("priority", "medium"),
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            "created_by": user_id,
        }

        result = await db.council_rooms.update_one(
            {"id": room_id},
            {"$push": {"action_plan.tasks": task}}
        )
        return {"task_id": task["id"], "room_id": room_id}

    elif action_type == "update_commitment":
        room_id = params.get("room_id")
        commitment_id = params.get("commitment_id")
        new_status = params.get("status", "completed")

        await db.council_rooms.update_one(
            {"id": room_id, "commitments.id": commitment_id},
            {
                "$set": {
                    "commitments.$.status": new_status,
                    "commitments.$.completed_at": datetime.utcnow().isoformat(),
                }
            }
        )
        return {"commitment_id": commitment_id, "status": new_status}

    elif action_type == "send_room_message":
        room_id = params.get("room_id")
        content = params.get("content", "")

        message = {
            "id": str(datetime.utcnow().timestamp()),
            "room_id": room_id,
            "user_id": user_id,
            "content": content,
            "type": "text",
            "created_at": datetime.utcnow().isoformat(),
        }

        await db.council_messages.insert_one(message)
        await db.council_rooms.update_one(
            {"id": room_id},
            {
                "$set": {"last_activity_at": datetime.utcnow().isoformat()},
                "$push": {"messages": message},
            }
        )
        return {"message_id": message["id"], "room_id": room_id}

    elif action_type == "add_to_calendar":
        # Calendar integration placeholder
        return {"status": "calendar_not_integrated", "requested_params": params}

    elif action_type == "create_reminder":
        reminder_at = params.get("reminder_at")
        # Ensure reminder_at is a datetime object
        if isinstance(reminder_at, str):
            try:
                reminder_at = datetime.fromisoformat(reminder_at.replace("Z", "+00:00"))
            except Exception:
                reminder_at = datetime.utcnow()  # fallback to now
        elif reminder_at is None:
            reminder_at = datetime.utcnow()  # default to now if not provided

        reminder = {
            "user_id": user_id,
            "text": params.get("text", ""),
            "reminder_at": reminder_at,
            "created_at": datetime.utcnow(),
            "completed": False,
        }
        await db.pulse_reminders.insert_one(reminder)
        return {"reminder_id": str(reminder["_id"])}

    elif action_type == "send_message":
        # Direct message placeholder
        return {"status": "messaging_not_integrated", "requested_params": params}

    else:
        raise ValueError(f"Unknown action type: {action_type}")


async def reverse_action(log_id: str, user_id: str) -> dict:
    """
    Reverse a previously executed AI action.
    Only works for reversible action types.
    """
    db = await get_database()

    log_entry = await db.pulse_action_log.find_one({"_id": log_id})
    if not log_entry:
        raise ValueError("Action log entry not found")

    if log_entry.get("user_id") != user_id:
        raise ValueError("Unauthorized: action does not belong to this user")

    if log_entry.get("status") != "completed":
        raise ValueError("Action has not been completed, cannot reverse")

    if log_entry.get("reversible") is False:
        raise ValueError("This action is not reversible")

    action_type = log_entry.get("action_type")
    action_params = log_entry.get("action_params", {})

    # Perform reversal based on action type
    if action_type == "create_task":
        room_id = action_params.get("room_id")
        task_id = action_params.get("task_id") or log_entry.get("result", {}).get("task_id")
        if room_id and task_id:
            await db.council_rooms.update_one(
                {"id": room_id},
                {"$pull": {"action_plan.tasks": {"id": task_id}}}
            )

    elif action_type == "update_commitment":
        room_id = action_params.get("room_id")
        commitment_id = action_params.get("commitment_id")
        if room_id and commitment_id:
            await db.council_rooms.update_one(
                {"id": room_id, "commitments.id": commitment_id},
                {
                    "$set": {
                        "commitments.$.status": "pending",
                        "commitments.$.completed_at": None,
                    }
                }
            )

    elif action_type == "send_room_message":
        room_id = action_params.get("room_id")
        message_id = log_entry.get("result", {}).get("message_id")
        if room_id and message_id:
            await db.council_messages.delete_one({"id": message_id, "user_id": user_id})

    # Mark the action as reversed
    await db.pulse_action_log.update_one(
        {"_id": log_entry["_id"]},
        {
            "$set": {
                "status": "reversed",
                "reversed_at": datetime.utcnow().isoformat(),
            }
        }
    )

    return {
        "success": True,
        "message": f"Action {action_type} reversed successfully",
        "original_log_id": str(log_entry["_id"]),
    }


async def get_action_history(user_id: str, limit: int = 20) -> list:
    """Get action history for a user."""
    db = await get_database()

    logs = await db.pulse_action_log.find(
        {"user_id": user_id}
    ).sort("executed_at", -1).limit(limit).to_list(limit)

    return [
        {
            "log_id": str(log["_id"]),
            "action_type": log.get("action_type"),
            "params": log.get("action_params", {}),
            "status": log.get("status"),
            "result": log.get("result"),
            "executed_at": log.get("executed_at"),
            "reversible": log.get("reversible", False),
        }
        for log in logs
    ]


async def _invalidate_action_caches(user_id: str, action_type: str):
    """Invalidate relevant caches after an action."""
    prefixes = [
        f"pulse:council_context:{user_id}",
        f"pulse:solutions_context:{user_id}",
        f"pulse:events_context:{user_id}",
        f"pulse:feed_context:{user_id}",
    ]
    for prefix in prefixes:
        await cache_manager.delete(prefix)

    # Also invalidate action log cache
    await cache_manager.delete(f"pulse:action_log:{user_id}")