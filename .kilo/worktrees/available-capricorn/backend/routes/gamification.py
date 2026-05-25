"""
Gamification Routes for GCN Backend
Handles leaderboard, badges, pulse alerts, and onboarding
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import hashlib

from core.database import db, SECTORS
from core.auth import get_current_user
from core.gamification import award_points, BADGES
from core.ai_service import get_ai_suggestions
from core.cache import cache_manager

router = APIRouter(prefix="/gamification", tags=["Gamification"])


def _generate_leaderboard_cache_key(sector: Optional[str], page: int, limit: int) -> str:
    """Generate cache key for leaderboard"""
    key_data = f"leaderboard:{sector or 'all'}:{page}:{limit}"
    return f"gamification:{hashlib.sha256(key_data.encode()).hexdigest()[:12]}"


# ============== LEADERBOARD ==============

@router.get("/leaderboard")
async def get_leaderboard(
    sector: Optional[str] = None,
    page: int = 1,
    limit: int = 20
):
    """Get impact points leaderboard with pagination
    
    Performance: Results are cached in Redis for 5 minutes to reduce DB load.
    Cache is invalidated when users earn points (in award_points function).
    """
    cache_key = _generate_leaderboard_cache_key(sector, page, limit)
    
    # Try to get cached leaderboard
    cached = await cache_manager.get(cache_key)
    if cached:
        return {**cached, "cached": True}
    
    query = {}
    if sector:
        query["sector"] = sector
    
    skip = (page - 1) * limit
    
    # Get total count for pagination
    total = await db.users.count_documents(query)
    
    leaders = await db.users.find(
        query,
        {"_id": 0, "password_hash": 0}
    ).sort("impact_points", -1).skip(skip).limit(limit).to_list(limit)
    
    result = {
        "leaderboard": leaders,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }
    
    # Cache for 5 minutes
    await cache_manager.set(cache_key, result, ttl=300)
    
    return result


@router.get("/badges")
async def get_all_badges():
    """Get all available badges"""
    return {"badges": BADGES}


# ============== AI PULSE ROUTES ==============

@router.get("/pulse/alerts")
async def get_pulse_alerts(current_user: dict = Depends(get_current_user)):
    """Get AI-generated pulse alerts for current issues"""
    user_sector = current_user.get("sector", "B")
    sector_name = SECTORS.get(user_sector, {}).get("name", "Business")
    
    context = f"Generate 3 brief, actionable global issue alerts relevant to the {sector_name} sector. Focus on current challenges that require cross-sector collaboration. Format as JSON array with fields: title, description, severity (high/medium/low), metrics_category, recommended_sectors (list of sector letters A-G)."
    
    ai_response = await get_ai_suggestions(context, "pulse")
    
    # Also get recent solutions that might be relevant
    recent_solutions = await db.solutions.find(
        {"sector_tags": user_sector, "status": "active"},
        {"_id": 0}
    ).sort("created_at", -1).limit(3).to_list(3)
    
    return {
        "ai_alerts": ai_response,
        "trending_solutions": recent_solutions
    }


@router.get("/pulse/quests")
async def get_impact_quests(current_user: dict = Depends(get_current_user)):
    """Get personalized impact quests"""
    user = current_user
    sector_name = SECTORS.get(user.get("sector", "B"), {}).get("name", "Business")
    
    context = f"Generate 3 personalized impact quests for a {sector_name} leader with {user.get('impact_points', 0)} impact points. Quests should be specific, achievable actions that contribute to global solutions. Format each quest with: title, description, points_reward (10-50), estimated_time, category (connect/create/collaborate)."
    
    ai_response = await get_ai_suggestions(context, "quest")
    
    return {"quests": ai_response}


# ============== ONBOARDING ROUTES ==============

@router.get("/onboarding/status")
async def get_onboarding_status(current_user: dict = Depends(get_current_user)):
    """Get current onboarding day and tasks"""
    day = current_user.get("onboarding_day", 1)
    
    onboarding_tasks = {
        1: {"title": "Complete Your Profile", "description": "Add your headline, bio, and photo", "action": "profile"},
        2: {"title": "AI Briefing", "description": "Get your personalized pulse on global issues", "action": "pulse"},
        3: {"title": "First Connection", "description": "Connect with a leader from another sector", "action": "connect"},
        4: {"title": "Join a War Room", "description": "Observe a strategy discussion", "action": "war-room"},
        5: {"title": "Shadow Cabinet", "description": "Find a mentor or mentee", "action": "mentorship"},
        6: {"title": "Your First Event", "description": "RSVP to an upcoming gathering", "action": "events"},
        7: {"title": "Legacy Dashboard", "description": "See your initial impact metrics", "action": "dashboard"}
    }
    
    return {
        "current_day": day,
        "task": onboarding_tasks.get(day, onboarding_tasks[7]),
        "completed_days": list(range(1, day))
    }


@router.post("/onboarding/advance")
async def advance_onboarding(current_user: dict = Depends(get_current_user)):
    """Advance to the next onboarding day"""
    current_day = current_user.get("onboarding_day", 1)
    if current_day < 7:
        new_day = current_day + 1
        await db.users.update_one({"id": current_user["id"]}, {"$set": {"onboarding_day": new_day}})
        await award_points(current_user["id"], "onboarding_day_completed", 10)
        return {"new_day": new_day, "message": "Onboarding advanced!"}
    return {"new_day": 7, "message": "Onboarding complete!"}


@router.get("/tour-status")
async def get_tour_status(current_user: dict = Depends(get_current_user)):
    """Check if user has completed the quick tour"""
    return {"tour_completed": current_user.get("tour_completed", False)}


@router.post("/tour-complete")
async def complete_tour(current_user: dict = Depends(get_current_user)):
    """Mark the quick tour as completed"""
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"tour_completed": True}}
    )
    await award_points(current_user["id"], "quick_tour_completed", 25)
    return {"tour_completed": True, "points_earned": 25}




@router.get("/my-progress")
async def get_my_progress(current_user: dict = Depends(get_current_user)):
    """Get current user's gamification progress"""
    return {
        "impact_points": current_user.get("impact_points", 0),
        "trust_score": current_user.get("trust_score", 0),
        "membership_tier": current_user.get("membership_tier", "observer"),
        "badges": current_user.get("badges", []),
        "connections_count": current_user.get("connections_count", 0),
        "solutions_count": current_user.get("solutions_count", 0),
        "events_attended": current_user.get("events_attended", 0),
        "vouches_received": current_user.get("vouches_received", 0),
        "milestones_completed": current_user.get("milestones_completed", 0),
        "mentorship_count": current_user.get("mentorship_count", 0),
        "profile_completeness": current_user.get("profile_completeness", 0),
        "onboarding_day": current_user.get("onboarding_day", 1),
    }


@router.get("/points-history")
async def get_points_history(
    limit: int = 20,
    skip: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """Get user's points earning history"""
    history = await db.points_history.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return {"history": history, "total_points": current_user.get("impact_points", 0)}
