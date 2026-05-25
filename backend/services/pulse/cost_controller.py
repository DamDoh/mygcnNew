"""
Pulse AI Cost Controller & Rate Limiter
Manages daily quotas, model costs, and graceful degradation.
"""
import json
from datetime import datetime, date, timedelta
from typing import Optional

from core.cache import cache_manager
from core.database import get_database


# Daily limits per trust tier
DAILY_LIMITS = {
    "bronze":  {"requests": 20,  "tokens": 20_000,  "briefings": 1},
    "silver":  {"requests": 50,  "tokens": 50_000,  "briefings": 1},
    "gold":    {"requests": 100, "tokens": 100_000, "briefings": 2},
    "council": {"requests": 200, "tokens": 200_000, "briefings": 3},
}

# Estimated cost per 1K tokens for different models
MODEL_COSTS = {
    "gpt-4o":          {"input": 0.005,  "output": 0.015},
    "gpt-4o-mini":     {"input": 0.00015, "output": 0.0006},
    "claude-3.5-sonnet": {"input": 0.003,  "output": 0.015},
    "gpt-4o":          {"input": 0.005,  "output": 0.015},
    "gpt-4o-mini":    {"input": 0.00015, "output": 0.0006},
}

# Fallback model mapping for quota exhaustion
FALLBACK_MODEL = "gpt-4o-mini"
DEFAULT_MODEL = "gpt-4o"


async def check_and_consume_quota(
    user_id: str,
    trust_tier: str,
    estimated_tokens: int,
    model: str = "gpt-4o",
    is_briefing: bool = False,
) -> bool:
    """
    Check if user has quota remaining and consume if available.

    Args:
        user_id: The user's unique identifier
        trust_tier: User's trust tier (bronze/silver/gold/council)
        estimated_tokens: Estimated tokens this request will use
        model: The LLM model being used
        is_briefing: Whether this request is for a daily briefing (counts against briefing limit)

    Returns:
        True if quota is available, False if limit exceeded
    """
    today = date.today().isoformat()
    cache_key = f"pulse:quota:{user_id}:{today}"

    # Get current quota from cache
    quota_data = await cache_manager.get(cache_key)
    if quota_data:
        quota = quota_data if isinstance(quota_data, dict) else json.loads(quota_data)
    else:
        quota = {"requests": 0, "tokens": 0, "cost_usd": 0.0, "briefings": 0}

    limits = DAILY_LIMITS.get(trust_tier.lower(), DAILY_LIMITS["bronze"])

    # Check request limit
    current_requests = quota.get("requests", 0)
    if current_requests >= limits["requests"]:
        return False

    # Check token limit
    current_tokens = quota.get("tokens", 0)
    if current_tokens + estimated_tokens > limits["tokens"]:
        return False

    # Check briefing limit if this is a briefing request
    if is_briefing:
        current_briefings = quota.get("briefings", 0)
        if current_briefings >= limits["briefings"]:
            return False

    # Consume quota
    model_costs = MODEL_COSTS.get(model, MODEL_COSTS["gpt-4o"])
    estimated_cost = (estimated_tokens / 1000) * model_costs["input"]

    quota["requests"] = current_requests + 1
    quota["tokens"] = current_tokens + estimated_tokens
    quota["cost_usd"] = quota.get("cost_usd", 0.0) + estimated_cost

    if is_briefing:
        quota["briefings"] = quota.get("briefings", 0) + 1

    ttl = int((datetime.now().replace(hour=23, minute=59, second=59) - datetime.now()).total_seconds()) + 60
    await cache_manager.set(cache_key, quota, ttl=ttl)

    # Also persist to DB for billing/analytics
    await _persist_quota_to_db(user_id, today, quota)

    return True


async def _persist_quota_to_db(user_id: str, today: str, quota: dict):
    """Persist daily quota to MongoDB for billing and analytics."""
    db = await get_database()
    update_doc = {
        "$set": {
            "requests": quota.get("requests", 0),
            "tokens_used": quota.get("tokens", 0),
            "cost_usd": round(quota.get("cost_usd", 0.0), 6),
            "updated_at": datetime.utcnow().isoformat(),
        }
    }
    # Include briefings if present
    if "briefings" in quota:
        update_doc["$set"]["briefings"] = quota["briefings"]
    await db.pulse_quota.update_one(
        {"user_id": user_id, "date": today},
        update_doc,
        upsert=True,
    )


async def get_quota_status(user_id: str, trust_tier: str = "bronze") -> dict:
    """Get user's remaining daily quota."""
    today = date.today().isoformat()
    cache_key = f"pulse:quota:{user_id}:{today}"

    quota_data = await cache_manager.get(cache_key)
    if quota_data:
        quota = quota_data if isinstance(quota_data, dict) else json.loads(quota_data)
    else:
        # Try DB
        db = await get_database()
        db_quota = await db.pulse_quota.find_one({"user_id": user_id, "date": today})
        if db_quota:
            quota = {
                "requests": db_quota.get("requests", 0),
                "tokens": db_quota.get("tokens_used", 0),
                "cost_usd": db_quota.get("cost_usd", 0.0),
                "briefings": db_quota.get("briefings", 0),
            }
        else:
            quota = {"requests": 0, "tokens": 0, "cost_usd": 0.0, "briefings": 0}

    limits = DAILY_LIMITS.get(trust_tier.lower(), DAILY_LIMITS["bronze"])

    return {
        "requests_used": quota.get("requests", 0),
        "requests_remaining": max(0, limits["requests"] - quota.get("requests", 0)),
        "requests_limit": limits["requests"],
        "tokens_used": quota.get("tokens", 0),
        "tokens_remaining": max(0, limits["tokens"] - quota.get("tokens", 0)),
        "tokens_limit": limits["tokens"],
        "cost_usd_today": round(quota.get("cost_usd", 0.0), 4),
        "briefings_used": quota.get("briefings", 0),
        "briefings_limit": limits["briefings"],
        "model_recommendation": _get_recommended_model(
            quota.get("tokens_remaining", 0),
            quota.get("requests_remaining", 0)
        ),
    }


def _get_recommended_model(remaining_tokens: int, remaining_requests: int) -> str:
    """Recommend which model to use based on remaining quota."""
    if remaining_tokens > 50_000 and remaining_requests > 10:
        return "gpt-4o"  # Full quality
    elif remaining_tokens > 10_000:
        return "gpt-4o-mini"  # Efficient fallback
    else:
        return "gpt-4o-mini"  # Always safe fallback


async def get_daily_usage_summary(user_id: str, days: int = 7) -> dict:
    """Get usage summary for the last N days."""
    db = await get_database()
    today = date.today()

    usage = []
    total_cost = 0.0
    total_tokens = 0
    total_requests = 0

    for i in range(days):
        day = (today - timedelta(days=i)).isoformat()
        record = await db.pulse_quota.find_one({"user_id": user_id, "date": day})
        if record:
            cost = record.get("cost_usd", 0.0)
            tokens = record.get("tokens_used", 0)
            requests = record.get("requests", 0)
            usage.append({
                "date": day,
                "requests": requests,
                "tokens": tokens,
                "cost_usd": round(cost, 4),
            })
            total_cost += cost
            total_tokens += tokens
            total_requests += requests

    return {
        "period_days": days,
        "total_requests": total_requests,
        "total_tokens": total_tokens,
        "total_cost_usd": round(total_cost, 4),
        "daily_breakdown": sorted(usage, key=lambda x: x["date"]),
   }


from datetime import timedelta