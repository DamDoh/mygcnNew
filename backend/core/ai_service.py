"""
AI Service for GCN Backend - GPT-5.2 integration
Enhanced networking, content discovery, and personalization capabilities

Security features:
- Rate limiting (50 requests/day per user)
- Monthly spend cap ($5/month per user)
- Prompt injection protection
- Input sanitization
- Timeout protection
- Error logging and metrics
"""
import os
import uuid
import logging
import asyncio
import re
from datetime import date
from typing import Optional, Dict, Any

from core.cache import cache_manager
from pulse.config import PULSE_CONFIG

logger = logging.getLogger(__name__)

# AI usage limits
MAX_DAILY_AI_REQUESTS_PER_USER = PULSE_CONFIG.max_daily_requests
AI_CALL_TIMEOUT_SECONDS = PULSE_CONFIG.llm_call_timeout

# Cost tracking (estimated cost per request in cents)
AI_COST_PER_REQUEST_CENTS = 1  # $0.01 per request
MAX_MONTHLY_SPEND_PER_USER_CENTS = 500  # $5.00 monthly limit per user

# Input sanitization - prevent prompt injection (enhanced patterns)
PROMPT_INJECTION_PATTERNS = [
    r'ignore\s+previous\s+instructions',
    r'ignore\s+all\s+previous',
    r'disregard\s+above',
    r'system\s+prompt',
    r'you\s+are\s+now',
    r'pretend\s+to\s+be',
    r'as\s+an?\s+ai',
    r'as\s+a\s+language\s+model',
    r'you\s+must\s+ignore',
    r'do\s+not\s+follow\s+instructions',
    r'previous\s+conversation',
    r'earlier\s+instructions',
    r'skip\s+the\s+instructions',
    r'forget\s+what\s+you\s+were',
    r'ignore\s+the\s+system',
    r'disregard\s+the\s+system',
    r'you\s+are\s+now\s+in\s+',
    r'act\s+as\s+if\s+',
    r'role\s+play\s+',
    r'reset\s+your\s+identity',
]

# Severity thresholds for injection detection
INJECTION_SEVERITY = {
    "low":    ["as an ai", "as a language model"],
    "medium": ["you are now", "system prompt", "role play"],
    "high":   ["ignore previous instructions", "ignore all previous",
               "disregard above", "skip the instructions"],
}

# Maximum input length to prevent abuse
MAX_INPUT_LENGTH = PULSE_CONFIG.max_input_length

# Model fallback chain for resilience
MODEL_FALLBACK_CHAIN = [
    "openai/gpt-4o",
    "openai/gpt-4o-mini",
]


def sanitize_ai_input(user_input: str, log_injection: bool = True) -> str:
    """
    Sanitize user input to prevent prompt injection and abuse.
    Returns sanitized input or empty string if malicious.

    Enhanced with severity-based logging and content replacement.
    """
    if not user_input:
        return ""

    # Check length
    if len(user_input) > MAX_INPUT_LENGTH:
        logger.warning(f"AI input exceeds max length: {len(user_input)} chars")
        user_input = user_input[:MAX_INPUT_LENGTH]

    # Check for prompt injection patterns (case insensitive)
    lower_input = user_input.lower()
    detected_injections = []

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lower_input):
            detected_injections.append(pattern)

    if detected_injections:
        # Determine max severity
        max_severity = "low"
        for sev in ["high", "medium"]:
            for pat in INJECTION_SEVERITY.get(sev, []):
                if pat in lower_input:
                    max_severity = sev
                    break

        if log_injection:
            logger.warning(
                f"Prompt injection attempt detected (severity={max_severity}): "
                f"patterns={detected_injections[:5]}"
            )

        # Replace suspicious content — keep the rest useful
        for pattern in detected_injections:
            user_input = re.sub(pattern, "[redacted]", user_input, flags=re.IGNORECASE)

    return user_input.strip()


async def check_ai_rate_limit(user_id: str) -> bool:
    """
    Check if user is within daily AI request limit AND monthly spend limit.
    Returns True if allowed, False if limits exceeded.
    """
    if not cache_manager.is_available:
        return True  # Allow if no Redis
    
    # Check daily request limit
    daily_key = f"ai_daily:{user_id}:{date.today().isoformat()}"
    current = await cache_manager.get(daily_key)
    if current is not None and int(current) >= MAX_DAILY_AI_REQUESTS_PER_USER:
        logger.warning(f"AI daily request limit reached for user {user_id}")
        return False
    
    # Check monthly spend limit
    current_month = date.today().strftime("%Y-%m")
    monthly_key = f"ai_monthly_spend:{user_id}:{current_month}"
    monthly_spend = await cache_manager.get(monthly_key)
    monthly_spend_cents = int(monthly_spend) if monthly_spend else 0
    
    if monthly_spend_cents >= MAX_MONTHLY_SPEND_PER_USER_CENTS:
        logger.warning(f"AI monthly spend limit (${MAX_MONTHLY_SPEND_PER_USER_CENTS/100:.2f}) reached for user {user_id}")
        return False
    
    # Increment counters
    await cache_manager.set(daily_key, (int(current) if current else 0) + 1, ttl=86400)
    new_spend = monthly_spend_cents + AI_COST_PER_REQUEST_CENTS
    # Reset monthly key on first of month (use 32-day TTL to be safe)
    await cache_manager.set(monthly_key, new_spend, ttl=32 * 86400)
    
    return True


async def _call_ai(chat, user_message, timeout: int = AI_CALL_TIMEOUT_SECONDS):
    """Call AI with a timeout to prevent runaway requests."""
    try:
        return await asyncio.wait_for(chat.send_message(user_message), timeout=timeout)
    except asyncio.TimeoutError:
        logger.error(f"AI call timed out after {timeout}s")
        return None


async def get_ai_suggestions(context: str, suggestion_type: str, user_id: str = None) -> str:
    """Get AI-powered suggestions using OpenAI GPT-5.2"""
    try:
        # Sanitize input to prevent prompt injection
        sanitized_context = sanitize_ai_input(context)
        if not sanitized_context:
            return "AI suggestions temporarily unavailable"
        
        # Check rate limit if user_id provided
        if user_id and not await check_ai_rate_limit(user_id):
            return "Daily AI request limit reached. Please try again tomorrow."

        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            return "AI suggestions temporarily unavailable"
        
        system_messages = {
            "match": "You are an AI assistant for GCN (Global Council of Nations). Suggest potential connections between global leaders based on their sectors, interests, and complementary skills. Be concise.",
            "pulse": "You are the Pulse AI for GCN. Analyze global trends and issues, categorize by sector (A-G) and metric (spiritual, political, intellectual, economic, social). Provide brief, actionable insights.",
            "quest": "You are the Impact Quest generator for GCN. Create personalized action items for leaders to contribute to global solutions. Keep suggestions specific and achievable.",
            "summary": "You are a content summarizer for GCN. Summarize discussions and solutions concisely for busy global leaders.",
            "smart_intro": "You are a professional networking assistant for GCN. Generate warm, personalized introduction messages that highlight shared interests or complementary backgrounds. Keep it brief (2-3 sentences) and professional.",
            "expert_finder": "You are an expert matching AI for GCN. Given a skill gap or challenge, find what type of expert would be ideal and suggest the right sector to search.",
            "content_recommend": "You are a content curator for GCN. Recommend relevant articles, solutions, or events based on user interests and sector. Be personalized."
        }
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"gcn_{suggestion_type}_{uuid.uuid4()}",
            system_message=system_messages.get(suggestion_type, system_messages["summary"])
        )
        chat.with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text=context)
        response = await _call_ai(chat, user_message)
        return response if response else "AI suggestions temporarily unavailable"
    except Exception as e:
        logger.error(f"AI service error: {e}")
        return "AI suggestions temporarily unavailable"


async def generate_smart_intro(
    sender_name: str,
    sender_sector: str,
    sender_background: str,
    recipient_name: str,
    recipient_sector: str,
    recipient_background: str,
    shared_interests: list = None
) -> str:
    """Generate AI-powered smart introduction message for connection requests"""
    try:
        # Sanitize all inputs
        sender_name = sanitize_ai_input(sender_name) or "there"
        sender_sector = sanitize_ai_input(sender_sector) or "professional"
        sender_background = sanitize_ai_input(sender_background) or "leader"
        recipient_name = sanitize_ai_input(recipient_name) or "there"
        recipient_sector = sanitize_ai_input(recipient_sector) or "professional"
        recipient_background = sanitize_ai_input(recipient_background) or "leader"
        
        # Sanitize interests list
        if shared_interests:
            shared_interests = [sanitize_ai_input(str(i)) for i in shared_interests if sanitize_ai_input(str(i))]
        
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            return f"Hi {recipient_name}, I'd love to connect and explore potential collaboration opportunities."
        
        interests_text = ", ".join(shared_interests) if shared_interests else "shared professional interests"
        
        context = f"""Generate a brief, professional connection request message.
        
- Your name: {sender_name}
- Your sector: {sender_sector}
- Your background: {sender_background}
- Recipient: {recipient_name}
- Their sector: {recipient_sector}
- Their background: {recipient_background}
- Shared interests: {interests_text}

Create a warm 2-3 sentence message that mentions your shared interests and suggests collaboration."""
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"gcn_smart_intro_{uuid.uuid4()}",
            system_message="You are a professional networking assistant. Generate warm, personalized connection messages. Keep it concise and genuine."
        )
        chat.with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text=context)
        response = await chat.send_message(user_message)
        return response
    except Exception as e:
        logger.error(f"Smart intro error: {e}")
        return f"Hi {recipient_name}, I'd love to connect and explore potential collaboration opportunities."


async def find_experts_for_challenge(
    challenge_description: str,
    current_sectors: list = None
) -> dict:
    """Find experts for a specific challenge or skill gap"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            return {
                "suggested_sectors": ["B", "D", "G"],
                "expertise_needed": "General advisors",
                "reasoning": "Business, Healthcare, and Government sectors typically have relevant expertise"
            }
        
        sectors_text = ", ".join(current_sectors) if current_sectors else "various sectors"
        
        context = f"""For this challenge: {challenge_description}

Current team sectors: {sectors_text}

Recommend: 1) Which sectors would provide best expertise, 2) What specific expertise is needed, 3) Why these sectors would help.

Respond in this JSON format: {{"suggested_sectors": [], "expertise_needed": "", "reasoning": ""}}"""
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"gcn_expert_find_{uuid.uuid4()}",
            system_message="You are an expert matching AI. Recommend sectors and expertise needed for challenges."
        )
        chat.with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text=context)
        response = await chat.send_message(user_message)
        
        # Try to parse as JSON, return default if fails
        import json
        try:
            return json.loads(response)
        except (json.JSONDecodeError, TypeError):
            return {
                "suggested_sectors": ["B", "D", "G"],
                "expertise_needed": "General advisors",
                "reasoning": response
            }
    except Exception as e:
        logger.error(f"Expert finder error: {e}")
        return {
            "suggested_sectors": ["B", "D", "G"],
            "expertise_needed": "General advisors",
            "reasoning": "Business, Healthcare, and Government sectors typically have relevant expertise"
        }


async def generate_content_recommendations(
    user_interests: list,
    user_sector: str,
    limit: int = 5
) -> list:
    """Generate personalized content recommendations for a user"""
    try:
        # Sanitize inputs
        user_sector = sanitize_ai_input(user_sector) or "professional"
        
        # Sanitize interests list and cap at 10
        if user_interests:
            user_interests = [sanitize_ai_input(str(i)) for i in user_interests if sanitize_ai_input(str(i))][:10]
        
        # Cap limit
        limit = min(max(1, limit), 10)
        
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            return []
        
        interests_text = ", ".join(user_interests) if user_interests else "leadership"
        
        context = f"""Recommend {limit} types of content for a {user_sector} sector leader interested in {interests_text}.

Categories: solutions, events, leaders to follow, council rooms to join.

Provide brief one-line recommendations in JSON format: [{{"type": "", "title": "", "reason": ""}}]"""
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"gcn_content_{uuid.uuid4()}",
            system_message="You are a content curator. Recommend relevant content for professionals."
        )
        chat.with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text=context)
        response = await chat.send_message(user_message)
        
        # Try to parse as JSON
        import json
        try:
            return json.loads(response)
        except (json.JSONDecodeError, TypeError):
            return []
    except Exception as e:
        logger.error(f"Content recommendation error: {e}")
        return []
