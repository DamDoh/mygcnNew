"""
Feed AI Service
AI-powered feed composition and content suggestions.
"""
import json
import os
from datetime import datetime, timedelta

from core.database import get_database
from core.cache import cache_manager
from core.ai_service import sanitize_ai_input
from pulse.config import PULSE_CONFIG
from pulse.exceptions import LLMServiceError
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker


async def _call_llm_feed(func_name: str, prompt: str, model: str = None):
    """Execute LLM call with retry and circuit breaker for feed operations."""
    if model is None:
        model = PULSE_CONFIG.default_model
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')

    if not api_key:
        raise LLMServiceError("EMERGENT_LLM_KEY not configured")

    async def _send():
        chat = LlmChat(
            api_key=api_key,
            session_id=f"feed_{func_name}_{datetime.now().timestamp()}",
            system_message="You are a content strategist.",
        )
        chat.with_model(model)
        return await chat.send_message(UserMessage(text=prompt))

    return await call_with_circuit_breaker(
        _send,
        circuit_name=f"feed_{func_name}",
    )


async def compose_post(
    user_id: str,
    topic: str = None,
    post_type: str = "insight",
) -> dict:
    """
    Draft a feed post tailored to the user's sector, voice, and current activity.
    """
    db = await get_database()

    user = await db.users.find_one({"_id": user_id})
    if not user:
        return {"error": "User not found"}

    profile = {
        "full_name": user.get("full_name", ""),
        "sector": user.get("sector", ""),
        "headline": user.get("headline", ""),
        "country": user.get("country", ""),
        "impact_points": user.get("impact_points", 0),
    }

    # Get writing style preference from memory
    writing_style = "professional, direct, inspiring"
    memory = await cache_manager.get(f"pulse:ai_memory:{user_id}")
    if memory:
        if isinstance(memory, str):
            try:
                memory = json.loads(memory)
            except json.JSONDecodeError:
                memory = {}
        memory_data = memory.get("memory", memory) if isinstance(memory, dict) else {}
        writing_style = memory_data.get("communication_style", "professional, direct, inspiring")

    if not topic:
        active_rooms = await _get_active_rooms(user_id, db)
        trending = await _get_trending_in_sector(user.get("sector"), db)

        suggestion_prompt = f"""{profile['full_name']} is a {profile['sector']} sector leader on GCN.
Their recent activity: {active_rooms[:200]}
Trending in their sector: {trending[:200]}

Suggest 5 compelling things they could post about right now.
Each suggestion: topic + why it's timely + hook sentence.
Respond as JSON array: [{{"topic": "...", "why": "...", "hook": "..."}}]"""

        try:
            response = await _call_llm_feed(f"suggest_{user_id}", suggestion_prompt, model=PULSE_CONFIG.fallback_model)
            try:
                suggestions = json.loads(response)
                return {"suggestions": suggestions, "type": "suggestions"}
            except json.JSONDecodeError:
                pass
        except LLMServiceError:
            pass

        return {
            "suggestions": [
                {
                    "topic": "Global collaboration in your sector",
                    "why": "Always timely and engagement-driving",
                    "hook": "What if the biggest breakthrough came from an unexpected partnership?",
                },
            ],
            "type": "suggestions",
            "fallback": True,
        }

    system_prompt = f"""You are writing a GCN feed post for {profile['full_name']}, a {profile['sector']} sector leader.

Their writing style: {writing_style}
Their country: {profile['country']}

Guidelines:
- 150-300 words
- Opens with a strong hook (not "I am" or "Today I")
- Specific and concrete — real examples, not vague statements
- Ends with a question or call to action engaging their network
- 3-5 relevant hashtags at end

IMPORTANT: Mark this clearly as "DRAFT — review before posting" at the top."""

    prompt = f"Write a GCN feed post. Type: {post_type}. Topic: {topic}"

    try:
        response = await retry_with_backoff(
            _call_llm_feed, f"compose_{user_id}", prompt,
        )
    except LLMServiceError:
        response = "AI service temporarily unavailable"

    return {
        "draft": response,
        "type": "draft",
        "requires_review": True,
        "fallback": False,
    }


async def draft_reply(
    user_id: str,
    post_id: str,
    angle: str = "support",
) -> dict:
    """
    Draft a reply to a feed post that adds value.
    """
    db = await get_database()

    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        return {"error": "Post not found"}

    user = await db.users.find_one({"_id": user_id}, {"_id": 0, "full_name": 1, "sector": 1, "headline": 1, "skills": 1})
    if not user:
        return {"error": "User not found"}

    angles = {
        "support": "supporting and building on their point",
        "challenge": "respectfully challenging or offering a different perspective",
        "question": "asking a thoughtful follow-up question",
        "expertise": "sharing relevant expertise or experience",
        "experience": "sharing a related personal experience",
    }

    prompt = f"""Draft a reply to this GCN post.
Reply angle: {angles.get(angle, 'adding value')}

POST:
Author: {post.get('author_name', 'Unknown')} ({post.get('author_sector', '?')} sector)
Content: {post.get('content', '')[:300]}

YOUR PROFILE:
Name: {user.get('full_name', '')}
Sector: {user.get('sector', '')}
Expertise: {', '.join(user.get('skills', [])[:5])}

Guidelines:
- 2-4 sentences
- Adds genuine value (new perspective, relevant experience, useful resource)
- Professional and warm
- Does NOT start with "Great post!"
- Mark as "DRAFT — review before sending"
"""

    try:
        response = await retry_with_backoff(
            _call_llm_feed, f"reply_{user_id}_{post_id}", prompt,
        )
    except LLMServiceError:
        response = "(AI service temporarily unavailable — please draft manually)"

    return {"draft": response, "type": "draft"}


async def get_what_to_post(user_id: str) -> dict:
    """Suggest what the user should post about."""
    return await compose_post(user_id)


async def _get_active_rooms(user_id: str, db) -> str:
    """Get user's active room summary."""
    rooms = await db.council_rooms.find(
        {"members.user_id": user_id, "deleted_at": None}
    ).to_list(50)

    active = []
    for room in rooms:
        title = room.get("title", "Untitled")
        objective = room.get("objective", "")[:60]
        active.append(f"- {title}: {objective}")

    return "\n".join(active) if active else "No active council rooms"


async def _get_trending_in_sector(sector: str, db) -> str:
    """Get trending topics in user's sector."""
    seven_days_ago = (datetime.utcnow() - timedelta(days=7)).isoformat()
    posts = await db.feed_posts.find(
        {"created_at": {"$gte": seven_days_ago}, "author_sector": sector}
    ).sort("created_at", -1).limit(10).to_list(10)

    topics = [p.get("content", "")[:150] for p in posts if p.get("content")]
    return "\n".join([f"- {t}" for t in topics[:5]]) if topics else "No trending posts in your sector yet"