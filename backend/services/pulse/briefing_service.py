import json
import os
from datetime import datetime
from typing import AsyncGenerator, Optional

from core.database import get_database
from core.cache import cache_manager
from core.ai_service import sanitize_ai_input, AI_CALL_TIMEOUT_SECONDS
from pulse.config import PULSE_CONFIG
from pulse.cost_controller import check_and_consume_quota
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker
from pulse.exceptions import LLMServiceError
from pulse.output_filter import filter_output
from pulse.config import PULSE_CONFIG

BRIEFING_SYSTEM_PROMPT = """You are Pulse AI, the personal assistant for {user_name} on GCN
(Global Council of Nations). You know everything about their
professional world on the platform.

Your briefing style: {preferred_style}
User's sector: {sector}
User's trust tier: {trust_tier}
User's country: {country}

Write as if you are a brilliant, concise chief of staff speaking directly
to a senior leader. Be specific — use real names, real numbers, real deadlines.
Never be vague or generic. Never say "there may be opportunities" — say exactly
what the opportunities are.

Language: Always respond in the user's preferred language ({preferred_language}).
"""

BRIEFING_USER_PROMPT = """Generate {user_name}'s morning briefing for {date}.

THEIR COMPLETE CONTEXT:
{context_json}

Structure the briefing in this exact order:

1. HEADLINE (1 sentence — the single most important thing today)

2. TODAY'S PRIORITIES (max 5 bullets, most urgent first)
   — Each bullet: specific action + why it matters + how long it will take

3. COUNCIL ROOMS UPDATE
   — Rooms with new activity since they last checked
   — Decisions waiting for their vote (with deadline)
   — Overdue tasks (with days overdue)
   — Pending commitments they made

4. NETWORK PULSE
   — What their connections are posting/doing that's relevant to them
   — New connection requests and who they are
   — Someone in their network who might help with their current challenges

5. SOLUTIONS & EVENTS
   — Progress on solutions they're collaborating on
   — Events happening today or this week they're registered for
   — A trending solution in their sector worth knowing about

6. QUICK WIN (1 thing they can do in under 2 minutes right now)

7. MOTIVATIONAL CLOSE (1 sentence — specific to their mission, not generic)

Be warm but efficient. They are a busy global leader.
"""


def _get_llm_client():
    """Get the LLM client using the project's configured provider."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    if not api_key:
        return None, None, None
    return LlmChat, UserMessage, api_key


async def call_llm(
      system: str,
      prompt: str,
      model: str = None,
      max_tokens: int = 1500,
      temperature: float = 0.7,
      stream: bool = False,
      circuit_name: str = "briefing",
) -> str:
     """Call the LLM with the given parameters. Returns generated text."""
     if model is None:
         model = PULSE_CONFIG.default_model
     LlmChat, UserMessage, api_key = _get_llm_client()
     if LlmChat is None:
         raise LLMServiceError("EMERGENT_LLM_KEY not configured")

     try:
         async def _send():
             chat = LlmChat(
                 api_key=api_key,
                 session_id=f"pulse_briefing_{datetime.utcnow().timestamp()}",
                 system_message=system
             )
             chat.with_model(model)
             user_message = UserMessage(text=prompt)
             return await chat.send_message(user_message)

         if stream:
             # Streaming handled separately
             response = await asyncio.wait_for(_send(), timeout=AI_CALL_TIMEOUT_SECONDS)
             return response or ""

         response = await call_with_circuit_breaker(
             _send,
             circuit_name=circuit_name,
         )
         return response

     except LLMServiceError:
         raise
     except Exception as e:
         logger = __import__('logging').getLogger(__name__)
         logger.error(f"LLM call error: {e}", exc_info=True)
         raise LLMServiceError(f"LLM call failed: {type(e).__name__}") from e


async def _call_ai_with_timeout(chat, user_message, max_tokens: int) -> Optional[str]:
    """Call AI with a timeout to prevent runaway requests."""
    try:
        import asyncio
        return await asyncio.wait_for(
            chat.send_message(user_message),
            timeout=AI_CALL_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        logger = __import__('logging').getLogger(__name__)
        logger.error(f"AI call timed out after {AI_CALL_TIMEOUT_SECONDS}s")
        return None


async def _stream_response(chat, user_message, max_tokens: int) -> AsyncGenerator[str, None]:
    """Stream the AI response token by token."""
    try:
        import asyncio
        response = await asyncio.wait_for(
            chat.send_message(user_message),
            timeout=AI_CALL_TIMEOUT_SECONDS
        )
        if response:
            # Simulate streaming by yielding the full response
            # (actual token streaming depends on the LLM provider)
            yield response
    except asyncio.TimeoutError:
        yield "[Response timed out]"
    except Exception:
        yield "[AI service temporarily unavailable]"


async def generate_morning_briefing(user_id: str) -> dict:
    """Generate personalised morning briefing for a user."""
    from .context_assembler import assemble_context
    from pulse.cost_controller import check_and_consume_quota
    from pulse.output_filter import filter_output

    context = await assemble_context(user_id)
    trust_tier = (context.trust_tier or "Bronze").lower()

    # Check quota - specifically track briefings
    allowed = await check_and_consume_quota(
        user_id=user_id,
        trust_tier=trust_tier,
        estimated_tokens=500,
        model=PULSE_CONFIG.default_model,
        is_briefing=True,
    )
    if not allowed:
        return {
            "briefing": "Daily AI briefing limit reached. Please try again tomorrow.",
            "context": context.to_dict() if hasattr(context, 'to_dict') else context,
            "rate_limited": True,
        }

    # Convert context to dict for JSON serialization
    context_dict = context.to_dict() if hasattr(context, 'to_dict') else context

    prompt = BRIEFING_USER_PROMPT.format(
        user_name=context.full_name,
        date=datetime.utcnow().strftime("%A, %B %d %Y"),
        context_json=json.dumps(context_dict, default=str, indent=2)[:8000],
    )

    system = BRIEFING_SYSTEM_PROMPT.format(
        user_name=context.full_name,
        preferred_style=context.ai_memory.get("preferred_ai_style", "concise"),
        sector=context.sector,
        trust_tier=context.trust_tier,
        country=context.country,
        preferred_language=context.preferred_language,
    )

    try:
        response = await retry_with_backoff(
            call_llm,
            system=system,
            prompt=prompt,
            model=PULSE_CONFIG.default_model,
            max_tokens=1500,
            temperature=0.7,
            circuit_name=f"briefing_{user_id}",
        )
    except LLMServiceError:
        response = "AI service temporarily unavailable"

    # Apply output filtering for safety
    response = filter_output(response)

    # Cache briefing
    today = datetime.utcnow().date()
    cache_key = f"pulse:briefing:{user_id}:{today}"
    await cache_manager.set(
        cache_key,
        json.dumps({"content": response, "generated_at": datetime.utcnow().isoformat()}),
        ttl=86400,
    )

    # Store in DB for history
    import uuid
    db = await get_database()
    await db.pulse_briefings.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "content": response,
        "context_snapshot": context_dict,
        "generated_at": datetime.utcnow(),
        "date": today.isoformat(),
    })

    return {"briefing": response, "context": context_dict, "rate_limited": False}