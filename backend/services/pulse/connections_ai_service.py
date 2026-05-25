"""
Connections AI Service
AI-powered relationship management and networking.
"""
import json
import os
from datetime import datetime

from core.database import get_database
from core.cache import cache_manager
from pulse.config import PULSE_CONFIG
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker
from pulse.exceptions import LLMServiceError


async def _call_llm_connections(func_name: str, prompt: str, model: str = None):
    """Execute LLM call with retry and circuit breaker for connection operations."""
    if model is None:
        model = PULSE_CONFIG.default_model
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')

    if not api_key:
        raise LLMServiceError("EMERGENT_LLM_KEY not configured")

    async def _send():
        chat = LlmChat(
            api_key=api_key,
            session_id=f"connections_{func_name}_{datetime.now().timestamp()}",
            system_message="You help with professional networking on GCN.",
        )
        chat.with_model(model)
        return await chat.send_message(UserMessage(text=prompt))

    return await call_with_circuit_breaker(
        _send,
        circuit_name=f"connections_{func_name}",
    )


async def draft_connection_request(
    user_id: str,
    target_user_id: str,
    context: str = None,
) -> dict:
    """
    Draft a personalised connection request.
    AI analyses both profiles to find genuine common ground.
    """
    db = await get_database()

    my_profile = await db.users.find_one({"_id": user_id}, {"_id": 0, "password_hash": 0})
    their_profile = await db.users.find_one({"_id": target_user_id}, {"_id": 0, "password_hash": 0})

    if not my_profile or not their_profile:
        return {"error": "Profile not found"}

    # Get mutual connections
    my_connections = await db.connections.find({
        "$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"target_id": user_id, "status": "accepted"},
        ]
    }).to_list(100)

    my_conn_ids = set()
    for c in my_connections:
        my_conn_ids.add(c["target_id"])
        my_conn_ids.add(c["requester_id"])

    their_connections = await db.connections.find({
        "$or": [
            {"requester_id": target_user_id, "status": "accepted"},
            {"target_id": target_user_id, "status": "accepted"},
        ]
    }).to_list(100)

    their_conn_ids = set()
    for c in their_connections:
        their_conn_ids.add(c["target_id"])
        their_conn_ids.add(c["requester_id"])

    mutual = list(my_conn_ids & their_conn_ids)

    prompt = f"""Draft a personalised GCN connection request message.
Keep it to 3-4 sentences max. Warm, professional, genuine.

SENDER: {my_profile.get('full_name', '')} ({my_profile.get('sector', '')} sector, {my_profile.get('headline', '')})
RECIPIENT: {their_profile.get('full_name', '')} ({their_profile.get('sector', '')} sector, {their_profile.get('headline', '')})
MUTUAL CONNECTIONS: {len(mutual)} shared connections
ADDITIONAL CONTEXT: {context or 'None provided'}

Find 1-2 genuine points of connection between them.
Do NOT use generic phrases like "I'd love to connect" or "expand my network".
Be specific about WHY this connection makes sense for both of them.

DRAFT — review before sending."""

    try:
        response = await retry_with_backoff(
            _call_llm_connections,
            f"conn_req_{user_id}_{target_user_id}",
            prompt,
        )
    except LLMServiceError:
        return {
            "draft": f"Hi {their_profile.get('full_name', 'there')}, I'd love to connect and explore potential collaboration opportunities.",
            "fallback": True,
        }

    return {
        "draft": response,
        "mutual_connections": len(mutual),
        "common_sector": my_profile.get("sector") == their_profile.get("sector"),
    }


async def network_intelligence(
    user_id: str,
    challenge: str,
) -> dict:
    """
    Find the best people in user's network who can help with a challenge.
    """
    db = await get_database()

    my_profile = await db.users.find_one({"_id": user_id}, {"_id": 0, "password_hash": 0})
    if not my_profile:
        return {"matches": []}

    # Get connections with profiles
    connections = await db.connections.aggregate([
        {"$match": {"$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"target_id": user_id, "status": "accepted"},
        ]}},
        {"$lookup": {
            "from": "users",
            "localField": "target_id",
            "foreignField": "id",
            "as": "target_profile"
        }},
        {"$lookup": {
            "from": "users",
            "localField": "requester_id",
            "foreignField": "id",
            "as": "requester_profile"
        }},
        {"$limit": 50}
    ]).to_list(50)

    connection_profiles = []
    for conn in connections:
        if conn.get("target_id") != user_id:
            profile = conn.get("target_profile", [{}])[0]
        else:
            profile = conn.get("requester_profile", [{}])[0]
        if profile:
            connection_profiles.append(profile)

    profiles_json = json.dumps(
        [{"full_name": p.get("full_name", ""), "sector": p.get("sector", ""),
          "headline": p.get("headline", ""), "skills": p.get("skills", [])}
         for p in connection_profiles[:50]],
        default=str
    )

    prompt = f"""{my_profile.get('full_name', '')} is trying to solve: "{challenge}"

From their GCN connections, find the top 5 who can help:
{profiles_json}

For each top match:
1. Why they're relevant (be specific)
2. Draft a 2-sentence message asking for help
3. Best way to approach them

Rank by: relevance > mutual context > ease of asking"""

    try:
        response = await retry_with_backoff(
            _call_llm_connections, f"net_intel_{user_id}", prompt,
        )

        try:
            parsed = json.loads(response)
            return {"matches": parsed}
        except (json.JSONDecodeError, TypeError):
            return {"matches": [], "raw_response": response}
    except LLMServiceError:
        return {
            "matches": [],
            "fallback": True,
            "message": "AI service temporarily unavailable — browse connections manually",
        }


async def draft_message_to_connection(
    user_id: str,
    target_user_id: str,
    context: str = None,
) -> dict:
    """Draft a message to an existing connection."""
    db = await get_database()

    my_profile = await db.users.find_one({"_id": user_id}, {"_id": 0, "password_hash": 0})
    their_profile = await db.users.find_one({"_id": target_user_id}, {"_id": 0, "password_hash": 0})

    if not my_profile or not their_profile:
        return {"error": "Profile not found"}

    prompt = f"""Draft a message from {my_profile.get('full_name', '')} to {their_profile.get('full_name', '')} on GCN.

Context: {context or 'General networking message'}

Their background: {their_profile.get('headline', '')} ({their_profile.get('sector', '')} sector)

Guidelines:
- Professional, warm, concise
- Reference shared interests or mutual connections
- Have a clear purpose or call to action

DRAFT — review before sending."""

    try:
        response = await retry_with_backoff(
            _call_llm_connections, f"msg_{user_id}_{target_user_id}", prompt,
        )
    except LLMServiceError:
        response = "(AI service temporarily unavailable — please draft manually)"

    return {"draft": response}