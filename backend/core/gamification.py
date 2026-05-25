"""
Gamification utilities for GCN Backend
Points, badges, and trust score management
"""
import uuid
from datetime import datetime, timezone
import logging

from core.database import db
from core.auth import calculate_trust_score, get_trust_tier
from core.cache import cache_manager

logger = logging.getLogger(__name__)


async def award_points(user_id: str, action_type: str, points: int, reference_id: str = None):
    """Award impact points to a user"""
    log_doc = {
        "id": str(uuid.uuid4()),
        "profile_id": user_id,
        "action_type": action_type,
        "points_earned": points,
        "reference_id": reference_id,
        "earned_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.impact_points_log.insert_one(log_doc)
    await db.users.update_one({"id": user_id}, {"$inc": {"impact_points": points}})
    
    # Invalidate leaderboard cache when points are awarded
    await _invalidate_leaderboard_cache()
    
    # Check for badge awards and tier update
    await check_and_update_tier(user_id)


async def _invalidate_leaderboard_cache() -> None:
    """Invalidate leaderboard cache when user earns points"""
    try:
        if cache_manager.is_available and cache_manager.redis:
            # Delete all leaderboard cache keys - match pattern from gamification.py route
            keys = await cache_manager.redis.keys("gamification:*")
            if keys:
                await cache_manager.redis.delete(*keys)
    except Exception as e:
        logger.warning(f"Failed to invalidate leaderboard cache: {e}")


async def check_and_update_tier(user_id: str):
    """
    Check if user's trust score warrants a tier upgrade and update accordingly.
    Uses Redis lock to prevent race conditions on concurrent updates.
    """
    if not cache_manager.is_available:
        return
    
    lock_key = f"lock:trust_score:{user_id}"
    lock_acquired = False
    
    try:
        # Acquire distributed lock (5 second expiry)
        lock_acquired = await cache_manager.redis.set(lock_key, "1", nx=True, ex=5)
        if not lock_acquired:
            # Another update is in progress, skip this one
            # It will be retried on the next action
            logger.debug(f"Trust score update skipped for {user_id} - lock held")
            return
        
        # Fetch user inside lock
        user = await db.users.find_one({"id": user_id})
        if not user:
            return
        
        # Calculate trust score
        new_trust_score = calculate_trust_score(user)
        new_tier = get_trust_tier(new_trust_score)
        current_tier = user.get("membership_tier", "bronze")
        
        # Only update if tier changed (upgrade or downgrade)
        if new_tier != current_tier:
            await db.users.update_one(
                {"id": user_id},
                {"$set": {"trust_score": new_trust_score, "membership_tier": new_tier}}
            )
            
            # Create notification for tier upgrade
            if _is_upgrade(new_tier, current_tier):
                await _create_tier_notification(user_id, new_tier)
    finally:
        # Always release lock if we acquired it
        if lock_acquired and cache_manager.is_available:
            try:
                await cache_manager.redis.delete(lock_key)
            except Exception:
                pass


def _is_upgrade(new_tier: str, current_tier: str) -> bool:
    """Check if new tier is higher than current tier"""
    tier_order = ["bronze", "silver", "gold", "council"]
    return tier_order.index(new_tier) > tier_order.index(current_tier)


async def _create_tier_notification(user_id: str, new_tier: str):
    """Create notification for tier upgrade"""
    try:
        from core.notifications import create_notification
        await create_notification(
            user_id=user_id,
            notif_type="tier_upgrade",
            title="🎉 Tier Upgraded!",
            message=f"Congratulations! You've been upgraded to {new_tier.title()} tier.",
            link="/profile"
        )
    except Exception:
        pass  # Don't fail points award if notification fails


# Badge definitions
BADGES = [
    {"id": "newcomer", "name": "Newcomer", "description": "Welcome to GCN!", "icon": "star"},
    {"id": "centurion", "name": "Centurion", "description": "Earned 100+ impact points", "icon": "trophy"},
    {"id": "thought_leader", "name": "Thought Leader", "description": "Authored 5+ Living Solutions", "icon": "lightbulb"},
    {"id": "networker", "name": "Networker", "description": "Attended 3+ events", "icon": "users"},
    {"id": "connector", "name": "Connector", "description": "Made 10+ connections", "icon": "link"},
    {"id": "council_member", "name": "Council Member", "description": "Reached Council tier trust score", "icon": "crown"},
    {"id": "mentor", "name": "Mentor", "description": "Part of Shadow Cabinet mentorship", "icon": "graduation-cap"},
    {"id": "crisis_responder", "name": "Crisis Responder", "description": "Participated in Flash Strategy event", "icon": "alert-triangle"}
]
