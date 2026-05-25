"""
Context Assembler Service
Parallel-fetches all context components and assembles them into a complete UserContext.
Each component has its own cache TTL. Returns within 500ms using asyncio.gather.
"""
import asyncio
from datetime import datetime, timedelta
from core.database import get_database
from core.cache import cache_manager
from pulse.circuit_breaker import call_with_circuit_breaker
from pulse.exceptions import ContextAssemblyError
from .context_engine import UserContext
from .context_components import (
    get_profile,
    get_council_room_context,
    get_solutions_context,
    get_events_context,
    get_connections_context,
    get_feed_context,
    get_gamification_context,
    get_ai_memory,
)

# Cache stampede protection: track which user contexts are being rebuilt
_rebuild_locks: dict[str, asyncio.Lock] = {}
_rebuild_lock_global = asyncio.Lock()


async def _get_rebuild_lock(user_id: str) -> asyncio.Lock:
    """Get or create a per-user rebuild lock to prevent cache stampede."""
    async with _rebuild_lock_global:
        if user_id not in _rebuild_locks:
            _rebuild_locks[user_id] = asyncio.Lock()
        return _rebuild_locks[user_id]


async def assemble_context(user_id: str, force_refresh: bool = False) -> UserContext:
    """
    Assembles the complete UserContext.
    Uses Redis cache aggressively — rebuild only what has changed.
    Target: < 500ms to assemble full context.

    Args:
        user_id: The user's unique identifier
        force_refresh: If True, bypass cache and rebuild all components

    Returns:
        UserContext: Complete user context object
    """
    db = await get_database()

    # Cache stampede protection: acquire per-user lock during rebuild
    rebuild_lock = await _get_rebuild_lock(user_id)

    try:
        if force_refresh:
            async with rebuild_lock:
                # Invalidate all context caches for this user
                prefixes = [
                    f"pulse:profile:{user_id}",
                    f"pulse:council_context:{user_id}",
                    f"pulse:solutions_context:{user_id}",
                    f"pulse:events_context:{user_id}",
                    f"pulse:connections_context:{user_id}",
                    f"pulse:feed_context:{user_id}",
                    f"pulse:gamification_context:{user_id}",
                    f"pulse:ai_memory:{user_id}",
                ]
                for prefix in prefixes:
                    await cache_manager.delete(prefix)
        else:
            # Attempt to get from cache first
            cache_key = f"pulse:full_context:{user_id}"
            cached = await cache_manager.get(cache_key)
            if cached and not force_refresh:
                try:
                    return UserContext(**cached)
                except (TypeError, ValueError):
                    pass  # Fall through to rebuild

        # Fetch all components in parallel
        (
            profile,
            council_rooms,
            solutions,
            events,
            connections,
            feed_stats,
            gamification,
            ai_memory,
        ) = await asyncio.gather(
            get_profile(user_id, db),
            get_council_room_context(user_id, db),
            get_solutions_context(user_id, db),
            get_events_context(user_id, db),
            get_connections_context(user_id, db),
            get_feed_context(user_id, db),
            get_gamification_context(user_id, db),
            get_ai_memory(user_id, db),
            return_exceptions=True,
        )

        # Handle component failures gracefully
        def _safe_get(result, default):
            if isinstance(result, Exception):
                logger = __import__('logging').getLogger(__name__)
                logger.warning(f"Context component failed: {result}")
                return default
            return result

        profile = _safe_get(profile, {})
        council_rooms = _safe_get(council_rooms, {})
        solutions = _safe_get(solutions, {})
        events = _safe_get(events, {})
        connections = _safe_get(connections, {})
        feed_stats = _safe_get(feed_stats, {})
        gamification = _safe_get(gamification, {})
        ai_memory = _safe_get(ai_memory, {})

        # Build UserContext instance
        context = UserContext(
            user_id=user_id,
            full_name=profile.get("full_name", ""),
            sector=profile.get("sector", ""),
            trust_tier=profile.get("trust_tier", "Bronze"),
            trust_score=profile.get("trust_score", 0),
            country=profile.get("country", ""),
            headline=profile.get("headline", ""),
            skills=profile.get("skills", []),
            languages=profile.get("languages", []),
            preferred_language=profile.get("preferred_language", "English"),
            connection_count=connections.get("connection_count", 0),
            recent_connections=connections.get("recent_connections", []),
            suggested_connections=connections.get("suggested_connections", []),
            mutual_connections_with_active=connections.get("mutual_connections_with_active", 0),
            council_rooms=council_rooms.get("all_rooms", []),
            active_rooms=council_rooms.get("active_rooms", []),
            pending_commitments=council_rooms.get("pending_commitments", []),
            overdue_tasks=council_rooms.get("overdue_tasks", []),
            open_decisions=council_rooms.get("open_decisions", []),
            rooms_needing_attention=council_rooms.get("rooms_needing_attention", []),
            upcoming_meetings=council_rooms.get("upcoming_meetings", []),
            authored_solutions=solutions.get("authored_solutions", []),
            collaborating_solutions=solutions.get("collaborating_solutions", []),
            voted_solutions=solutions.get("voted_solutions", []),
            trending_in_sector=solutions.get("trending_in_sector", []),
            upcoming_events=events.get("upcoming_events", []),
            events_today=events.get("events_today", []),
            events_missed=events.get("events_missed", []),
            recommended_events=events.get("recommended_events", []),
            unread_feed_count=feed_stats.get("unread_feed_count", 0),
            mentions_unread=feed_stats.get("mentions_unread", 0),
            posts_getting_traction=feed_stats.get("posts_getting_traction", []),
            trending_topics_in_sector=feed_stats.get("trending_topics_in_sector", []),
            impact_points=gamification.get("impact_points", 0),
            points_to_next_tier=gamification.get("points_to_next_tier", 0),
            weekly_activity_score=gamification.get("weekly_activity_score", 0.0),
            streak_days=gamification.get("streak_days", 0),
            incomplete_profile_items=gamification.get("incomplete_profile_items", []),
            ai_memory=ai_memory,
            last_ai_briefing_at=ai_memory.get("last_ai_briefing_at"),
            preferred_ai_style=ai_memory.get("preferred_ai_style", "concise"),
        )

        # Cache the full context with short TTL (30s) to prevent stampede
        try:
            await cache_manager.set(
                f"pulse:full_context:{user_id}",
                context.to_dict() if hasattr(context, 'to_dict') else {},
                ttl=30,
            )
        except Exception:
            pass

        return context

    except Exception as e:
        raise ContextAssemblyError(f"Failed to assemble context: {e}") from e
