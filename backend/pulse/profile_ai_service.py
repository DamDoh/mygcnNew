"""
Profile AI Service
AI-powered profile improvement suggestions.
"""
import json
import os
from datetime import datetime

from core.database import get_database
from pulse.config import PULSE_CONFIG
from pulse.exceptions import LLMServiceError
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker


async def _call_llm_profile(func_name: str, prompt: str, model: str = None):
    """Execute LLM call with retry and circuit breaker for profile operations."""
    if model is None:
        model = PULSE_CONFIG.default_model
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')

    if not api_key:
        raise LLMServiceError("EMERGENT_LLM_KEY not configured")

    async def _send():
        chat = LlmChat(
            api_key=api_key,
            session_id=f"profile_{func_name}_{datetime.now().timestamp()}",
            system_message="You are a professional profile coach for GCN. Return ONLY valid JSON.",
        )
        chat.with_model(model)
        return await chat.send_message(UserMessage(text=prompt))

    return await call_with_circuit_breaker(
        _send,
        circuit_name=f"profile_{func_name}",
    )


async def profile_optimisation(user_id: str) -> dict:
    """
    AI reviews the profile and gives specific, actionable improvement suggestions.
    """
    db = await get_database()

    user = await db.users.find_one({"id": user_id})
    if not user:
        return {"error": "User not found", "suggestions": []}

    profile = await db.profiles.find_one({"user_id": user_id})
    if not profile:
        profile = {}

    trust_score = user.get("impact_points", 0)

    tier_thresholds = [
        (100, "Silver"),
        (300, "Gold"),
        (500, "Council"),
        (float("inf"), "Legend"),
    ]

    current_tier = "Bronze"
    next_tier = "Silver"
    for threshold, tier_name in tier_thresholds:
        if trust_score >= threshold:
            current_tier = tier_name
        elif trust_score < threshold and next_tier == "Silver":
            next_tier = tier_name
            points_needed = threshold - trust_score

    if current_tier == "Council":
        next_tier = "Legend"
        points_needed = "N/A"

    profile_data = {
        "bio": profile.get("bio", ""),
        "headline": profile.get("headline", ""),
        "skills": profile.get("skills", []),
        "sector": user.get("sector", ""),
        "country": user.get("country", ""),
        "full_name": user.get("full_name", ""),
    }

    prompt = f"""Review this GCN profile and give 5 specific improvements.
Be direct — say exactly what to add/change, not just "improve your bio".

PROFILE:
{json.dumps(profile_data, indent=2)[:1500]}

CURRENT TRUST TIER: {current_tier} ({trust_score} points)
NEXT TIER: {next_tier} ({points_needed if isinstance(points_needed, int) else 'N/A'} points needed)

For each suggestion:
- What specifically to add/change
- Why it matters (trust score, discovery, credibility)
- A draft of improved version

Focus on: bio completeness, skills relevance, headline impact,
achievement specificity, sector positioning.

Return as JSON array of suggestions with keys: section, current, suggestion, reason, draft"""

    try:
        response = await retry_with_backoff(
            _call_llm_profile, f"profile_opt_{user_id}", prompt,
        )

        try:
            suggestions = json.loads(response)
            if isinstance(suggestions, list):
                return {"suggestions": suggestions}
            elif isinstance(suggestions, dict) and "suggestions" in suggestions:
                return {"suggestions": suggestions["suggestions"]}
            else:
                return {"suggestions": [], "raw_response": response}
        except (json.JSONDecodeError, TypeError):
            import re
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                try:
                    suggestions = json.loads(json_match.group())
                    return {"suggestions": suggestions}
                except Exception:
                    pass
            return {"suggestions": [], "raw_response": response, "parse_error": "Could not parse LLM response"}
    except LLMServiceError:
        return {
            "suggestions": [
                {
                    "section": "bio",
                    "current": profile.get("bio", "Not set"),
                    "suggestion": "Add a professional bio describing your expertise and mission",
                    "reason": "Profiles with bios get 3x more connection requests and higher trust score",
                    "draft": "I am a dedicated professional in the [sector] sector, passionate about creating meaningful impact through [specific work]...",
                },
                {
                    "section": "headline",
                    "current": profile.get("headline", "Not set"),
                    "suggestion": "Create a specific, impact-focused headline that states your role and mission",
                    "reason": "Clear headlines help others understand your role instantly and improve search visibility",
                    "draft": "",
                },
                {
                    "section": "skills",
                    "current": profile.get("skills", []),
                    "suggestion": "Add 5-10 relevant skills for your sector that others might search for",
                    "reason": "Skills improve matching for collaboration opportunities and solution discovery",
                    "draft": "",
                },
                {
                    "section": "achievements",
                    "current": "Not specified",
                    "suggestion": "Add 2-3 concrete achievements with metrics",
                    "reason": "Specific achievements build credibility and demonstrate impact",
                    "draft": "",
                },
                {
                    "section": "sector_positioning",
                    "current": f"Sector: {user.get('sector', 'Not set')}",
                    "suggestion": "Elaborate on your specific focus within your sector",
                    "reason": "Helps connect with sector-specific initiatives and leaders",
                    "draft": "",
                },
            ],
            "fallback": True,
        }