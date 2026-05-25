from fastapi import APIRouter, HTTPException, Depends, Query, Request
from core.database import get_database
from core.auth import get_current_user
from core.cache import cache_manager
from core.tracing import get_traceparent
from services.pulse.briefing_service import generate_morning_briefing, call_llm
from services.pulse.context_assembler import assemble_context
from services.pulse.chat_service import chat, detect_intent
from services.pulse.cost_controller import check_and_consume_quota
from services.pulse.exceptions import LLMRateLimitError, LLMServiceError
from services.pulse.output_filter import filter_output, filter_json_output
from pulse.config import PULSE_CONFIG
from pulse.concurrent_limiter import request_limiter
from datetime import datetime, timedelta
from typing import Optional, List
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pulse", tags=["Pulse AI"])


@router.get("/briefing")
async def get_morning_briefing(
    refresh: bool = Query(False, description="Regenerate briefing even if cached"),
    current_user = Depends(get_current_user),
):
    """
    Get today's AI briefing. Cached per day.
    Pass ?refresh=true to regenerate.
    """
    db = await get_database()
    today = datetime.utcnow().date()
    user_id = str(current_user['id'])
    cache_key = f"pulse:briefing:{user_id}:{today}"

    if not refresh:
        cached = await cache_manager.get(cache_key)
        if cached:
            # cached is stored as JSON string or dict
            cached_data = cached if isinstance(cached, dict) else json.loads(cached) if isinstance(cached, str) else None
            if cached_data:
                return {"success": True, "data": cached_data, "cached": True}

    # Check quota before generating
    profile = await db.users.find_one({"id": user_id})
    if profile:
        trust_tier = profile.get("trust_tier", "Bronze")
        allowed = await check_and_consume_quota(
            user_id=user_id,
            trust_tier=trust_tier,
            estimated_tokens=500,
model=PULSE_CONFIG.default_model,
             is_briefing=True,
         )
        if not allowed:
            raise HTTPException(status_code=429, detail="Daily briefing limit reached")

    briefing_data = await generate_morning_briefing(user_id)
    return {"success": True, "data": briefing_data, "cached": False}


@router.get("/context")
async def get_user_context(current_user = Depends(get_current_user)):
    """
    Get the assembled user context for debugging/inspection.
    """
    context = await assemble_context(str(current_user['id']))
    return {"success": True, "data": context}


@router.post("/chat")
async def pulse_chat(
     message: dict,
     current_user = Depends(get_current_user),
     request: Request = None,
 ):
     """
     Chat with Pulse AI.
     Expects: {"message": "user message", "history": [], "room_context": null, "solution_context": null}
     """
     user_message = message.get("message", "")
     history = message.get("history", [])
     room_context = message.get("room_context")
     solution_context = message.get("solution_context")

     if not user_message or not user_message.strip():
         raise HTTPException(status_code=400, detail="Message cannot be empty")

     # Validate message length
     if len(user_message) > PULSE_CONFIG.max_input_length:
         raise HTTPException(status_code=400, detail=f"Message too long (max {PULSE_CONFIG.max_input_length} characters)")

     # Per-user concurrency check
     user_id = str(current_user['id'])
     if not request_limiter.acquire(user_id):
         raise HTTPException(status_code=429, detail="Too many concurrent AI requests. Please wait.")

     try:
         # Sanitize input
         from core.ai_service import sanitize_ai_input
         sanitized_message = sanitize_ai_input(user_message)
         if not sanitized_message:
             raise HTTPException(status_code=400, detail="Invalid message content")

         # Check quota
         db = await get_database()
         context = await assemble_context(user_id)
         profile = context.profile if hasattr(context, 'profile') else context.get("profile", {})
         trust_tier = getattr(profile, 'trust_tier', profile.get('trust_tier', 'Bronze'))

         quota_allowed = await check_and_consume_quota(
             user_id=user_id,
             trust_tier=trust_tier,
             estimated_tokens=len(sanitized_message) // 4,
             model=PULSE_CONFIG.default_model,
         )
         if not quota_allowed:
             raise LLMRateLimitError()

         # Use Pulse AI chat engine
         from services.pulse.chat_service import chat as pulse_chat
         response = await pulse_chat(
             user_id=user_id,
             message=sanitized_message,
             conversation_history=history,
             room_context=room_context,
             solution_context=solution_context,
         )

         return {"success": True, "data": response}
     finally:
         request_limiter.release(user_id)


@router.post("/chat/stream")
async def pulse_chat_stream(
     message: dict,
     current_user = Depends(get_current_user),
     request: Request = None,
 ):
     """Stream a chat response from Pulse AI (SSE)."""
     from fastapi.responses import StreamingResponse
     import asyncio

     from core.ai_service import sanitize_ai_input
     from pulse.exceptions import LLMRateLimitError

     user_message = message.get("message", "")
     history = message.get("history", [])
     room_context = message.get("room_context")
     solution_context = message.get("solution_context")

     if not user_message or not user_message.strip():
         raise HTTPException(status_code=400, detail="Message cannot be empty")

     user_id = str(current_user['id'])

     # Per-user concurrency check
     if not request_limiter.acquire(user_id):
         raise HTTPException(status_code=429, detail="Too many concurrent AI requests. Please wait.")

     try:
         # Sanitize input
         sanitized_message = sanitize_ai_input(user_message)
         if not sanitized_message:
             raise HTTPException(status_code=400, detail="Invalid message content")

         # Check quota
         db = await get_database()
         context = await assemble_context(user_id)
         profile = context.profile if hasattr(context, 'profile') else context.get("profile", {})
         trust_tier = getattr(profile, 'trust_tier', profile.get('trust_tier', 'Bronze'))

         allowed = await check_and_consume_quota(
             user_id=user_id,
             trust_tier=trust_tier,
             estimated_tokens=len(sanitized_message) // 4,
             model=PULSE_CONFIG.default_model,
         )
         if not allowed:
             raise LLMRateLimitError()

         # Use Pulse AI chat engine
         from services.pulse.chat_service import chat as pulse_chat
         response = await pulse_chat(
             user_id=user_id,
             message=sanitized_message,
             conversation_history=history,
             room_context=room_context,
             solution_context=solution_context,
         )

         # Stream the response
         async def event_generator():
             full_text = response.get("response", "") if isinstance(response, dict) else str(response)
             words = full_text.split()
             accumulated = ""

             for word in words:
                 accumulated += word + " "
                 yield "data: " + json.dumps({"type": "stream_chunk", "content": word}) + "\n\n"
                 await asyncio.sleep(0.02)

             yield "data: " + json.dumps({
                 "type": "stream_end",
                 "full_response": full_text,
                 "intent": response.get("intent") if isinstance(response, dict) else {},
                 "suggested_actions": response.get("suggested_actions", []) if isinstance(response, dict) else [],
                 "draft_content": response.get("draft_content") if isinstance(response, dict) else None,
                 "requires_user_action": response.get("requires_user_action", False) if isinstance(response, dict) else False,
             }) + "\n\n"

         return StreamingResponse(
             event_generator(),
             media_type="text/event-stream",
             headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
         )
     finally:
         request_limiter.release(user_id)


@router.get("/memory")
async def get_memory(current_user = Depends(get_current_user)):
    """Get user's AI memory."""
    from services.pulse.memory_service import get_memory
    memory = await get_memory(str(current_user['id']))
    return {"success": True, "data": memory}


@router.delete("/memory")
async def reset_memory(current_user = Depends(get_current_user)):
    """Reset user's AI memory."""
    from services.pulse.memory_service import reset_memory
    await reset_memory(str(current_user['id']))
    return {"success": True, "message": "AI memory reset"}


@router.get("/actions/history")
async def get_action_history(
     limit: int = Query(20, description="Number of actions to return"),
     current_user = Depends(get_current_user),
 ):
     """Get past AI actions log."""
     db = await get_database()
     actions = await db.pulse_action_log.find(
         {"user_id": str(current_user['id'])}
     ).sort("executed_at", -1).limit(limit).to_list(limit)

     # Remove internal _id
     actions_clean = []
     for a in actions:
         a.pop("_id", None)
         actions_clean.append(a)

     return {"success": True, "data": {"actions": actions_clean}}


@router.post("/actions/reverse/{log_id}")
async def reverse_action(
     log_id: str,
     current_user = Depends(get_current_user),
 ):
     """Reverse a previously executed AI action."""
     from services.pulse.action_executor import reverse_action
     from pulse.exceptions import LLMServiceError
     try:
         result = await reverse_action(log_id, str(current_user['id']))
         return {"success": True, "data": result}
     except ValueError as e:
         raise HTTPException(status_code=404, detail=str(e))
     except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to reverse action: {e}")


@router.get("/quota")
async def get_quota(current_user = Depends(get_current_user)):
     """Get remaining daily AI quota."""
     from services.pulse.cost_controller import get_quota_status
     status = await get_quota_status(str(current_user['id']))
     return {"success": True, "data": status}


# Pulse AI Notifications
@router.get("/notifications")
async def get_pulse_notifications(
     skip: int = Query(0, ge=0),
     limit: int = Query(20, ge=1, le=100),
     current_user = Depends(get_current_user),
 ):
     """Get user's Pulse AI proactive notifications."""
     db = await get_database()
     notifs = await db.pulse_notifications.find(
         {"user_id": str(current_user['id'])}
     ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)

     clean = []
     for n in notifs:
         n.pop("_id", None)
         clean.append(n)

     unread = await db.pulse_notifications.count_documents({
         "user_id": str(current_user['id']),
         "read": False
     })

     return {"success": True, "data": {"notifications": clean, "unread_count": unread}}


@router.post("/notifications/{notification_id}/read")
async def mark_pulse_notification_read(
     notification_id: str,
     current_user = Depends(get_current_user),
 ):
     """Mark a Pulse AI notification as read."""
     db = await get_database()
     result = await db.pulse_notifications.update_one(
         {"id": notification_id, "user_id": str(current_user['id'])},
         {"$set": {"read": True}}
     )
     if result.modified_count == 0:
         raise HTTPException(status_code=404, detail="Notification not found")
     return {"success": True}


# Feedback with output filtering
@router.post("/feedback")
async def submit_pulse_feedback(
     feedback: dict,
     current_user = Depends(get_current_user),
 ):
     """
     Submit feedback on an AI response (thumbs up/down).
     Also triggers feedback-based learning for future improvements.
     """
     response_id = feedback.get("response_id")
     rating = feedback.get("rating")
     comment = feedback.get("comment", "")

     if not response_id or rating not in ["like", "dislike"]:
         raise HTTPException(status_code=400, detail="Invalid feedback data")

     user_id = str(current_user['id'])

     from services.pulse.memory_service import record_feedback
     await record_feedback(user_id, response_id, rating)

     db = await get_database()
     await db.pulse_feedback.insert_one({
         "user_id": user_id,
         "response_id": response_id,
         "rating": rating,
         "comment": comment[:500],  # Truncate long comments
         "created_at": datetime.utcnow(),
     })

     # Enhanced feedback: Update memory with preference learning
     if rating == "like":
         # Reinforce the communication style used
         await db.pulse_memory.update_one(
             {"user_id": user_id},
             {
                 "$push": {"memory.liked_responses": {"$each": [response_id], "$slice": -100}},
                 "$set": {"updated_at": datetime.utcnow().isoformat()},
             },
             upsert=True
         )
     elif rating == "dislike":
         # Track for prompt adjustment
         await db.pulse_memory.update_one(
             {"user_id": user_id},
             {
                 "$push": {"memory.disliked_responses": {"$each": [response_id], "$slice": -100}},
                 "$set": {"updated_at": datetime.utcnow().isoformat()},
             },
             upsert=True
         )

     return {"success": True}



# Chat History endpoints
@router.get("/chat/history")
async def get_chat_history(
    limit: int = Query(50, description="Number of recent messages to return"),
    current_user = Depends(get_current_user),
):
    """Get user's recent chat conversation history."""
    db = await get_database()
    user_id = str(current_user['id'])

    # Find the most recent conversation for this user
    cursor = db.pulse_conversations.find({"user_id": user_id}).sort("last_message_at", -1).limit(1)
    recent_conversations = await cursor.to_list(1)

    if not recent_conversations:
        return {"success": True, "data": {"conversation": [], "session_id": None}}

    conv = recent_conversations[0]
    messages = conv.get("messages", [])[-limit:]  # Get last N messages

    return {
        "success": True,
        "data": {
            "conversation": messages,
            "session_id": conv.get("session_id"),
            "started_at": conv.get("started_at"),
        }
    }


@router.post("/chat/history")
async def save_chat_history(
    history_data: dict,
    current_user = Depends(get_current_user),
):
    """
    Save a chat turn to conversation history.
    Expects: {user_message, ai_response, intent}
    """
    db = await get_database()
    user_id = str(current_user['id'])

    user_message = history_data.get("user_message", "")
    ai_response = history_data.get("ai_response", "")
    intent = history_data.get("intent", {})

    if not user_message or not ai_response:
        raise HTTPException(status_code=400, detail="Both user_message and ai_response are required")

    # Sanitize inputs before storing
    from core.ai_service import sanitize_ai_input
    user_message = sanitize_ai_input(user_message) or user_message[:5000]
    ai_response = sanitize_ai_input(ai_response) or ai_response[:5000]

    # Validate intent is a dict
    if not isinstance(intent, dict):
        intent = {}

    now = datetime.utcnow()

    # Find the most recent conversation within the last 24 hours
    one_day_ago = now - timedelta(days=1)
    recent_conv_cursor = db.pulse_conversations.find(
        {"user_id": user_id, "last_message_at": {"$gte": one_day_ago}}
    ).sort("last_message_at", -1).limit(1)
    recent_conversations = await recent_conv_cursor.to_list(1)

    if recent_conversations:
        # Append to existing conversation
        conv = recent_conversations[0]
        conv_id = conv["_id"]

        await db.pulse_conversations.update_one(
            {"_id": conv_id},
            {
                "$push": {
                    "messages": {
                        "$each": [
                            {
                                "role": "user",
                                "content": user_message,
                                "timestamp": now,
                                "intent": intent,
                            },
                            {
                                "role": "assistant",
                                "content": ai_response,
                                "timestamp": now,
                                "intent": None,
                            },
                        ]
                    }
                },
                "$set": {"last_message_at": now}
            }
        )
    else:
        # Create a new conversation
        session_id = f"session_{user_id}_{int(now.timestamp())}"
        new_conv = {
            "user_id": user_id,
            "session_id": session_id,
            "messages": [
                {
                    "role": "user",
                    "content": user_message,
                    "timestamp": now,
                    "intent": intent,
                },
                {
                    "role": "assistant",
                    "content": ai_response,
                    "timestamp": now,
                    "intent": None,
                },
            ],
            "started_at": now,
            "last_message_at": now,
            "room_context": None,
            "solution_context": None,
        }
        await db.pulse_conversations.insert_one(new_conv)

    return {"success": True}
