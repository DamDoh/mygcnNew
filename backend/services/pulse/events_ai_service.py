"""
Events AI Service
AI-powered event preparation, follow-up, and maximisation.
"""
import json
import os
from datetime import datetime

from core.database import get_database
from core.cache import cache_manager
from pulse.config import PULSE_CONFIG
from pulse.exceptions import LLMServiceError
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker


async def _call_llm_events(func_name: str, prompt: str, model: str = None):
    """Execute LLM call with retry and circuit breaker for event operations."""
    if model is None:
        model = PULSE_CONFIG.default_model
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')

    if not api_key:
        raise LLMServiceError("EMERGENT_LLM_KEY not configured")

    async def _send():
        chat = LlmChat(
            api_key=api_key,
            session_id=f"events_{func_name}_{datetime.now().timestamp()}",
            system_message="You are a strategic event coach for GCN.",
        )
        chat.with_model(model)
        return await chat.send_message(UserMessage(text=prompt))

    return await call_with_circuit_breaker(
        _send,
        circuit_name=f"events_{func_name}",
    )


async def event_prep_brief(
    event_id: str,
    user_id: str,
) -> dict:
    """
    Generate a personalised prep brief before an event.
    """
    db = await get_database()

    event = await db.events.find_one({"_id": event_id})
    if not event:
        return {"error": "Event not found"}

    my_profile = await db.users.find_one({"_id": user_id}, {"_id": 0, "password_hash": 0})
    if not my_profile:
        return {"error": "User not found"}

    # Get attendees
    rsvps = await db.event_rsvps.find({"event_id": event_id, "status": "confirmed"}).to_list(200)
    attendee_ids = [r.get("user_id") for r in rsvps if r.get("user_id") != user_id][:50]
    attendees = []
    if attendee_ids:
        attendees_cursor = await db.users.find(
            {"id": {"$in": attendee_ids}},
            {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "headline": 1}
        ).to_list(50)
        attendees = [a for a in attendees_cursor]

    # Get user's council work
    council_work = []
    rooms = await db.council_rooms.find(
        {"members.user_id": user_id, "deleted_at": None}
    ).to_list(10)
    for room in rooms:
        council_work.append({
            "title": room.get("title", ""),
            "objective": room.get("objective", ""),
        })

    prompt = f"""Prepare {my_profile.get('full_name', '')} for this GCN event.

EVENT: {event.get('title', '')}
EVENT DESCRIPTION: {event.get('description', '')[:500]}
EVENT DATE: {event.get('date', 'TBD')}
EVENT FORMAT: {event.get('format', 'virtual')}

MY PROFILE: {my_profile.get('sector', '')} sector, {my_profile.get('headline', '')}

MY CURRENT WORK:
{chr(10).join([f"- {w['title']}: {w['objective'][:80]}" for w in council_work[:5]]) or "No council rooms"}

REGISTERED ATTENDEES (sample):
{chr(10).join([f"- {a.get('full_name', '')} ({a.get('sector', '')})" for a in attendees[:20]]) or "None loaded"}

Create a personalised event brief:
1. TOP 3 GOALS: Specific things to achieve at this event
2. PEOPLE TO FIND: 5 attendees + why they matter + conversation starter for each
3. TALKING POINTS: 3 things to discuss based on current work
4. QUESTIONS TO ASK: 3 questions for speakers/organisers
5. AFTER THE EVENT: 2-3 follow-up actions to take within 48 hours

Respond in JSON format with these keys: goals, people, talking_points, questions, follow_up"""

    try:
        response = await retry_with_backoff(
            _call_llm_events, f"event_prep_{user_id}_{event_id}", prompt,
        )

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "goals": [], "people": [], "talking_points": [],
                "questions": [], "follow_up": [],
                "raw_response": response,
            }
    except LLMServiceError:
        return {
            "goals": ["Attend and learn", "Network with peers", "Share your insights"],
            "people": [],
            "talking_points": [],
            "questions": [],
            "follow_up": ["Follow up with interesting contacts within 48h"],
            "fallback": True,
        }


async def post_event_followup(
    event_id: str,
    user_id: str,
    notes: str = None,
) -> dict:
    """
    Generate a post-event follow-up pack.
    """
    db = await get_database()

    event = await db.events.find_one({"_id": event_id})
    if not event:
        return {"error": "Event not found"}

    prompt = f"""Help {user_id} follow up after: {event.get('title', '')}
Their notes from the event: {notes or 'No notes provided'}
Event agenda/description: {event.get('description', '')[:500]}

Generate:
1. FOLLOW_UP_TEMPLATE: Generic template for following up with people met
2. FEED_POST_DRAFT: A post sharing key insights from the event
3. ACTION_ITEMS: 3 concrete next steps based on what they likely learned
4. COUNCIL_ROOM_ANGLE: If relevant, how this event could inform their council work

All drafts marked for review before sending. Respond as JSON."""

    try:
        response = await retry_with_backoff(
            _call_llm_events, f"event_followup_{user_id}_{event_id}", prompt,
        )

        try:
            return {"followup_pack": json.loads(response)}
        except json.JSONDecodeError:
            return {"followup_pack": {"raw_response": response}}
    except LLMServiceError:
        return {
            "followup_pack": {
                "follow_up_template": "",
                "feed_post_draft": "",
                "action_items": [],
                "council_room_angle": "",
            },
            "fallback": True,
        }