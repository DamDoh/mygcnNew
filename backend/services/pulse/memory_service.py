"""
Pulse AI Memory Service
Persistent AI memory that makes Pulse AI smarter with every interaction.
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any

from core.database import get_database
from core.cache import cache_manager
from pulse.config import PULSE_CONFIG


AI_MEMORY_SCHEMA = {
    "communication_style": str,
    "response_length_preference": str,
    "preferred_language": str,
    "focus_sectors": list,
    "key_challenges": list,
    "preferred_collaboration_style": str,
    "topics_discussed": list,
    "drafts_used": list,
    "features_used_most": list,
    "people_they_mention_often": list,
    "projects_following": list,
    "reminders_set": list,
    "liked_responses": list,
    "disliked_responses": list,
    "explicit_preferences": list,
}


async def get_memory(user_id: str) -> dict:
    """Get user's complete AI memory."""
    cache_key = f"pulse:ai_memory:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        # cached is already a dict (cache_manager deserializes JSON)
        if isinstance(cached, dict):
            return cached
        # If it's a string, parse it
        if isinstance(cached, str):
            try:
                return json.loads(cached)
            except json.JSONDecodeError:
                pass
        # Fallback: treat as already parsed
        return cached if cached else {}

    db = await get_database()
    memory_doc = await db.pulse_memory.find_one({"user_id": user_id})

    if memory_doc:
        memory = memory_doc.get("memory", {})
        # Ensure defaults
        for key, default_type in AI_MEMORY_SCHEMA.items():
            if key not in memory:
                memory[key] = default_type() if callable(default_type) else default_type
        memory["preferred_ai_style"] = memory.get("preferred_ai_style", "concise")
        memory["last_ai_briefing_at"] = memory_doc.get("last_ai_briefing_at")
    else:
        memory = {
            "communication_style": "professional",
            "response_length_preference": "standard",
            "preferred_language": "en",
            "focus_sectors": [],
            "key_challenges": [],
            "preferred_collaboration_style": "async",
            "topics_discussed": [],
            "drafts_used": [],
            "features_used_most": [],
            "people_they_mention_often": [],
            "projects_following": [],
            "reminders_set": [],
            "liked_responses": [],
            "disliked_responses": [],
            "explicit_preferences": [],
            "preferred_ai_style": "concise",
            "last_ai_briefing_at": None,
        }

    # Cache the dict directly
    await cache_manager.set(cache_key, memory, ttl=3600)
    return memory


async def update_memory_field(user_id: str, key: str, value: Any):
    """Update a specific field in user's AI memory."""
    db = await get_database()

    await db.pulse_memory.update_one(
        {"user_id": user_id},
        {
            "$set": {
                f"memory.{key}": value,
                "updated_at": datetime.utcnow().isoformat(),
            }
        },
        upsert=True,
    )

    # Invalidate cache
    cache_key = f"pulse:ai_memory:{user_id}"
    await cache_manager.delete(cache_key)


async def append_memory_list(user_id: str, key: str, value: Any, max_items: int = 50):
    """Append a value to a list field in AI memory."""
    db = await get_database()

    await db.pulse_memory.update_one(
        {"user_id": user_id},
        {
            "$push": {
                f"memory.{key}": {
                    "$each": [value],
                    "$slice": -max_items,  # Keep only last N items
                }
            },
            "$set": {"updated_at": datetime.utcnow().isoformat()},
        },
        upsert=True,
    )

    # Invalidate cache
    cache_key = f"pulse:ai_memory:{user_id}"
    await cache_manager.delete(cache_key)


async def record_feedback(user_id: str, response_id: str, feedback: str):
    """Record user feedback on AI responses (thumbs up/down)."""
    db = await get_database()

    if feedback == "like":
        await db.pulse_memory.update_one(
            {"user_id": user_id},
            {
                "$push": {
                    "memory.liked_responses": {
                        "$each": [response_id],
                        "$slice": -100,
                    }
                },
                "$set": {"updated_at": datetime.utcnow().isoformat()},
            },
            upsert=True,
        )
    elif feedback == "dislike":
        await db.pulse_memory.update_one(
            {"user_id": user_id},
            {
                "$push": {
                    "memory.disliked_responses": {
                        "$each": [response_id],
                        "$slice": -100,
                    }
                },
                "$set": {"updated_at": datetime.utcnow().isoformat()},
            },
            upsert=True,
        )

    # Invalidate cache
    cache_key = f"pulse:ai_memory:{user_id}"
    await cache_manager.delete(cache_key)


async def reset_memory(user_id: str):
    """Reset user's AI memory entirely."""
    db = await get_database()

    await db.pulse_memory.delete_one({"user_id": user_id})

    # Invalidate cache
    cache_key = f"pulse:ai_memory:{user_id}"
    await cache_manager.delete(cache_key)


async def learn_from_interaction(user_id: str, user_message: str, ai_response: str, intent: dict):
    """
    Learn from each interaction to improve future responses.
    Analyzes the interaction and updates memory with useful patterns.
    """
    import re

    db = await get_database()

    # Extract what to remember from the interaction
    learnings = []

    # Track intent patterns
    intent_type = intent.get("intent", "general")
    await append_memory_list(user_id, "topics_discussed", intent_type)

    # Track features used
    if intent.get("action"):
        await append_memory_list(user_id, "features_used_most", intent["action"])

    # Detect explicit preferences stated by user
    preference_patterns = [
        (r"(?:always|prefer|please)\s+(\w+)", "explicit_preferences"),
        (r"(?:keep it|make it)\s+(brief|short|concise|detailed|comprehensive)", "explicit_preferences"),
        (r"(?:in\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", "focus_sectors"),
    ]

    for pattern, memory_key in preference_patterns:
        matches = re.findall(pattern, user_message, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0]
            learnings.append((memory_key, match.strip()))

    # Apply learnings
    if learnings:
        await db.pulse_memory.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "updated_at": datetime.utcnow().isoformat(),
                    "last_interaction_at": datetime.utcnow().isoformat(),
                }
            },
            upsert=True,
        )

    # Invalidate cache
    cache_key = f"pulse:ai_memory:{user_id}"
    await cache_manager.delete(cache_key)