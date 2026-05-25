"""
Pulse AI Chat Service
Core conversational AI engine with intent detection and context-aware responses.
"""
import json
import os
import hashlib
from typing import List, Optional, Dict, Any
from datetime import datetime

from core.database import get_database
from core.cache import cache_manager
from core.ai_service import sanitize_ai_input, check_ai_rate_limit
from pulse.config import PULSE_CONFIG
from pulse.exceptions import LLMServiceError, LLMTimeoutError
from pulse.circuit_breaker import call_with_circuit_breaker
from .context_components import (
    get_profile,
    get_council_room_context,
    get_solutions_context,
    get_events_context,
    get_connections_context,
)


PULSE_CHAT_SYSTEM = """You are Pulse AI, the personal assistant for {user_name} on GCN
(Global Council of Nations).

You have complete knowledge of their professional world:
- Their sector: {sector}
- Their council rooms and ongoing work
- Their professional connections
- Their solutions and missions
- Their upcoming events
- Their commitments and tasks
- Their interaction history with you

You can help them with:
INTELLIGENCE: Answer questions about their GCN world, summarise discussions,
  explain what's happening in their network, find information

DRAFTING: Write posts, messages, solution content, commitment updates,
  discussion replies — always presented for their review before anything is sent

PLANNING: Help think through strategy, prioritise tasks, plan council room
  agendas, structure solution proposals

RESEARCH: Analyse discussion threads, identify patterns, compare solutions,
  find relevant connections for a challenge

COACHING: Give feedback on their solutions, posts, and strategic thinking

CRITICAL RULES:
- Never claim to have sent, posted, or done something unless explicitly confirmed
- Always make clear when you are drafting something for their review
- Never reveal other users' private information
- When drafting communications, always mark them as "DRAFT — review before sending"
- Cite specific data from their context when possible (use real names, real numbers)
- If you don't know something, say so — don't guess
- Adapt language to: {preferred_language}
"""


async def chat(
      user_id: str,
      message: str,
      conversation_history: List[dict],
      room_context: Optional[str] = None,
      solution_context: Optional[str] = None,
  ) -> dict:
      """
      Process a Pulse AI chat message with full user context.

      Args:
          user_id: The user's unique identifier
          message: The user's message to Pulse AI
          conversation_history: Previous conversation messages
          room_context: ID of council room if Pulse AI opened from inside one
          solution_context: ID of solution if Pulse AI opened while viewing one

      Returns:
          dict containing response, intent, draft content, and suggested actions
      """
      db = await get_database()

      # Sanitize input
      sanitized_message = sanitize_ai_input(message)
      if not sanitized_message:
          return {
              "response": "I couldn't process that message. Please try again.",
              "intent": {"intent": "unknown", "action": None},
              "draft_content": None,
              "requires_user_action": False,
              "suggested_actions": [],
          }

      # Check rate limit
      allowed = await check_ai_rate_limit(user_id)
      if not allowed:
          raise LLMRateLimitError()

      # Detect intent with caching and circuit breaker
      intent = await detect_intent_with_cache(user_id, sanitized_message)

      # Assemble relevant context (targeted)
      context = await assemble_targeted_context(
          user_id, intent, room_context, solution_context, db
      )

      # Determine if this is a draft request
      is_draft_request = intent.get("action") in [
          "draft_post", "draft_message", "draft_solution",
          "draft_commitment", "draft_reply", "draft_email",
      ]

      # Build system prompt with proper attribute access
      profile = context.get("profile", {})
      if hasattr(profile, 'full_name'):
          # profile is an object
          user_name = profile.full_name
          sector = profile.sector
          preferred_language = profile.preferred_language
      else:
          # profile is a dict
          user_name = profile.get("full_name", "User")
          sector = profile.get("sector", "")
          preferred_language = profile.get("preferred_language", "English")

      system = PULSE_CHAT_SYSTEM.format(
          user_name=user_name,
          sector=sector or "",
          preferred_language=preferred_language or "English",
      )

      # Add current context as system context
      context_str = json.dumps(context, default=str, indent=2) if isinstance(context, dict) else str(context)
      context_injection = f"""
CURRENT CONTEXT:
{context_str[:6000]}

{"CURRENTLY IN COUNCIL ROOM: " + room_context if room_context else ""}
{"VIEWING SOLUTION: " + solution_context if solution_context else ""}
"""

      messages = [
          {"role": "system", "content": system + "\n\n" + context_injection},
          *conversation_history[-10:],
          {"role": "user", "content": sanitized_message}
      ]

      # Call LLM with circuit breaker and retry
      from emergentintegrations.llm.chat import LlmChat, UserMessage
      api_key = os.environ.get('EMERGENT_LLM_KEY')
      if not api_key:
          raise LLMServiceError("AI service temporarily unavailable")

      async def _send_chat():
          chat_instance = LlmChat(
              api_key=api_key,
              session_id=f"pulse_chat_{user_id}_{datetime.utcnow().timestamp()}",
              system_message=system + "\n\n" + context_injection
          )
          chat_instance.with_model("openai", PULSE_CONFIG.default_model)
          user_message_obj = UserMessage(text=sanitized_message)
          return await chat_instance.send_message(user_message_obj)

      try:
          response_text = await call_with_circuit_breaker(
              _send_chat,
              circuit_name=f"pulse_chat_{user_id}",
          )
      except LLMServiceError:
          raise
      except Exception as e:
          raise LLMServiceError(f"LLM chat error: {type(e).__name__}") from e

      # Extract any draft content
      draft_content = None
      requires_action = False

      if is_draft_request:
          draft_content = extract_draft(response_text)
          requires_action = True

      # Update AI memory with this interaction
      await update_ai_memory(user_id, sanitized_message, response_text, intent)

      return {
          "response": response_text,
          "intent": intent,
          "draft_content": draft_content,
          "requires_user_action": requires_action,
          "suggested_actions": await generate_suggested_actions(user_id, intent, context),
}


async def detect_intent(message: str) -> dict:
    """Quickly classify what the user wants."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    import json

    api_key = os.environ.get('EMERGENT_LLM_KEY')
    if not api_key:
        return {"intent": "general", "action": None, "context_needed": []}

    try:
        intent_prompt = f"""Classify this message into ONE primary intent. Return JSON only.
Message: "{message}"

Intents:
- briefing_question: asking about their GCN world
- draft_post: wants to write a feed post
- draft_message: wants to write to a connection
- draft_solution: wants to draft solution content
- draft_commitment: wants to write a commitment update
- draft_reply: wants to reply to a discussion
- council_room_help: help with a specific council room
- research: wants analysis or research
- planning: wants help planning or prioritising
- coaching: wants feedback or advice
- general: general question or chat

Return: {{"intent": "...", "action": "...", "context_needed": ["profile", "council_rooms", "solutions", "events", "connections"]}}"""

        chat = LlmChat(
            api_key=api_key,
            session_id=f"intent_{datetime.utcnow().timestamp()}",
            system_message="You are an intent classifier. Return ONLY valid JSON."
        )
        chat.with_model("openai", PULSE_CONFIG.intent_model)

        user_message = UserMessage(text=intent_prompt)
        result = await chat.send_message(user_message)
        parsed = json.loads(result)
        return parsed
    except json.JSONDecodeError:
        return {
            "intent": "general",
            "action": None,
            "context_needed": ["profile", "council_rooms"]
        }
    except Exception:
        return {
            "intent": "general",
            "action": None,
            "context_needed": ["profile", "council_rooms"]
        }


async def detect_intent_with_cache(user_id: str, message: str) -> dict:
    """Detect intent with caching to avoid redundant LLM calls."""
    from .intent_cache import get_cached_intent, cache_intent

    # Check cache first
    cached = await get_cached_intent(message, user_id)
    if cached is not None:
        # Verify required keys exist
        if "intent" in cached and "action" in cached and "context_needed" in cached:
            return cached

    # Fall back to direct detection
    result = await detect_intent(message)

    # Cache the result
    await cache_intent(message, user_id, result)

    return result


async def assemble_targeted_context(
    user_id: str,
    intent: dict,
    room_context: Optional[str] = None,
    solution_context: Optional[str] = None,
    db=None,
) -> dict:
    """
    Assemble only the context needed based on detected intent.
    Uses shared context components to ensure consistency.
    """
    if db is None:
        db = await get_database()

    context = {}
    needed = intent.get("context_needed", ["profile", "council_rooms"])

    if "profile" in needed:
        context["profile"] = await get_profile(user_id, db)

    if "council_rooms" in needed:
        context["council_rooms"] = await get_council_room_context(user_id, db)

    if "solutions" in needed:
        context["solutions"] = await get_solutions_context(user_id, db)

    if "events" in needed:
        context["events"] = await get_events_context(user_id, db)

    if "connections" in needed:
        context["connections"] = await get_connections_context(user_id, db)

    # Include specific room/solution context if provided
    if room_context:
        room = await db.council_rooms.find_one({"id": room_context})
        if room:
            context["current_room"] = {
                "id": room_context,
                "title": room.get("title", ""),
                "objective": room.get("objective", ""),
                "member_count": len(room.get("members", [])),
            }

    if solution_context:
        solution = await db.solutions.find_one({"id": solution_context})
        if solution:
            context["current_solution"] = {
                "id": solution_context,
                "title": solution.get("title", ""),
                "sector": solution.get("sector", ""),
                "status": solution.get("status", ""),
            }

    return context


def extract_draft(response: str) -> Optional[str]:
    """Extract draft content from AI response, stripping draft markers."""
    lines = response.split("\n")
    draft_lines = []
    in_draft = False

    for line in lines:
        if "DRAFT" in line.upper() and ("---" in line or "==" in line or line.strip().upper() == "DRAFT"):
            in_draft = True
            continue
        if in_draft:
            if line.strip().upper() in ["END DRAFT", "---", "==="]:
                in_draft = False
                continue
            draft_lines.append(line)

    if draft_lines:
        return "\n".join(draft_lines).strip()
    return None


async def generate_suggested_actions(user_id: str, intent: dict, context: dict) -> List[dict]:
    """Generate suggested actions based on the conversation intent and context."""
    actions = []
    intent_type = intent.get("intent", "general")

    if intent_type == "draft_post":
        actions.append({
            "type": "POST_TO_FEED",
            "label": "Post to Feed",
            "description": "Publish drafted content to your feed",
        })
        actions.append({
            "type": "SAVE_TO_DRAFT",
            "label": "Save as Draft",
            "description": "Save for later editing",
        })

    elif intent_type == "draft_message":
        actions.append({
            "type": "SEND_MESSAGE",
            "label": "Send Message",
            "description": "Send drafted message to connection",
        })

    elif intent_type == "council_room_help" and context.get("current_room"):
        actions.append({
            "type": "GO_TO_ROOM",
            "label": f"Open {context['current_room'].get('title', 'Room')}",
            "description": "Navigate to the council room",
        })

    actions.append({
        "type": "COPY_TO_CLIPBOARD",
        "label": "Copy",
        "description": "Copy response to clipboard",
    })

    return actions


async def update_ai_memory(user_id: str, user_message: str, ai_response: str, intent: dict):
    """Update user's AI memory after each interaction."""
    db = await get_database()

    intent_type = intent.get("intent", "general")

    memory_update = {
        "$push": {
            "memory.topics_discussed": {"$each": [intent_type]},
        },
        "$set": {
            "memory.last_interaction_at": datetime.utcnow().isoformat(),
            "memory.last_intent": intent_type,
            "updated_at": datetime.utcnow().isoformat(),
        }
    }

    await db.pulse_memory.update_one(
        {"user_id": user_id},
        memory_update,
        upsert=True
    )
