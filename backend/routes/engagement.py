"""
Engagement and Motivation System for GCN
Enhanced leaderboards, achievements, real-time presence, and notifications
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points

router = APIRouter(prefix="/engagement", tags=["Engagement"])


# ==================== LEADERBOARDS ====================

@router.get("/leaderboard")
async def get_leaderboard(
    period: str = "all",
    category: str = "points",
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Enhanced leaderboard with multiple categories"""
    now = datetime.now(timezone.utc)
    time_filter = {}
    
    if period == "week":
        start = now - timedelta(days=7)
        time_filter = {"created_at": {"$gte": start.isoformat()}}
    elif period == "month":
        start = now - timedelta(days=30)
        time_filter = {"created_at": {"$gte": start.isoformat()}}

    if category == "points":
        pipeline = [
            {"$match": time_filter},
            {"$group": {"_id": "$profile_id", "total": {"$sum": "$points_earned"}}},
            {"$sort": {"total": -1}},
            {"$limit": limit}
        ]
        results = await db.impact_points_log.aggregate(pipeline).to_list(limit)
        user_ids = [r["_id"] for r in results]
        users = await db.users.find({"id": {"$in": user_ids}}, {"_id": 0, "password_hash": 0}).to_list(len(user_ids))
        user_map = {u["id"]: u for u in users}
        
        leaderboard = []
        for r in results:
            user = user_map.get(r["_id"])
            if user:
                leaderboard.append({
                    "user_id": r["_id"],
                    "name": user.get("full_name"),
                    "sector": user.get("sector"),
                    "points": r["total"],
                    "rank": len(leaderboard) + 1
                })
    else:
        leaderboard = []

    return {"leaderboard": leaderboard, "period": period, "category": category}


# ==================== REAL-TIME PRESENCE ====================

@router.post("/presence")
async def update_presence(
    status: str,
    current_activity: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Update user's presence status"""
    now = datetime.now(timezone.utc).isoformat()
    
    await db.user_presence.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"status": status, "current_activity": current_activity, "last_seen": now}},
        upsert=True
    )
    return {"message": "Presence updated"}


@router.get("/online")
async def get_online_users(current_user: dict = Depends(get_current_user)):
    """Get currently online users"""
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    
    online = await db.user_presence.find({
        "last_seen": {"$gte": cutoff},
        "status": {"$in": ["online", "away", "busy"]}
    }).to_list(50)
    
    user_ids = [u["user_id"] for u in online]
    users = await db.users.find({"id": {"$in": user_ids}}, {"_id": 0, "password_hash": 0}).to_list(len(user_ids))
    user_map = {u["id"]: u for u in users}
    
    result = []
    for o in online:
        user = user_map.get(o["user_id"])
        if user and o["user_id"] != current_user["id"]:
            result.append({
                "name": user.get("full_name"),
                "sector": user.get("sector"),
                "status": o.get("status"),
                "current_activity": o.get("current_activity")
            })
    
    return {"online_users": result, "count": len(result)}


# ==================== ACHIEVEMENTS ====================

# Council Room specific achievements
COUNCIL_ROOM_ACHIEVEMENTS = [
    {
        "id": "room_creator",
        "name": "Founder",
        "description": "Created your first council room",
        "criteria": {"rooms_created": 1},
        "icon": "🏠",
        "tier": "bronze",
        "points": 50
    },
    {
        "id": "room_builder",
        "name": "Room Builder",
        "description": "Created 5 council rooms",
        "criteria": {"rooms_created": 5},
        "icon": "🏗️",
        "tier": "silver",
        "points": 150
    },
    {
        "id": "room_master",
        "name": "Room Master",
        "description": "Created 10 council rooms",
        "criteria": {"rooms_created": 10},
        "icon": "👑",
        "tier": "gold",
        "points": 300
    },
    {
        "id": "team_captain",
        "name": "Team Captain",
        "description": "Led your first team",
        "criteria": {"teams_leaded": 1},
        "icon": "🧢",
        "tier": "silver",
        "points": 75
    },
    {
        "id": "team_leader",
        "name": "Team Leader",
        "description": "Led 5 teams",
        "criteria": {"teams_leaded": 5},
        "icon": "👑",
        "tier": "gold",
        "points": 200
    },
    {
        "id": "decision_maker",
        "name": "Decision Maker",
        "description": "Created 5 decisions",
        "criteria": {"decisions_created": 5},
        "icon": "⚖️",
        "tier": "bronze",
        "points": 50
    },
    {
        "id": "consensus_builder",
        "name": "Consensus Builder",
        "description": "Achieved 3 unanimous decisions",
        "criteria": {"unanimous_votes": 3},
        "icon": "🤝",
        "tier": "gold",
        "points": 250
    },
    {
        "id": "milestone_master",
        "name": "Milestone Master",
        "description": "Completed 10 milestones",
        "criteria": {"milestones_completed": 10},
        "icon": "🎯",
        "tier": "gold",
        "points": 200
    },
    {
        "id": "task_completer",
        "name": "Task Completer",
        "description": "Completed 20 tasks in council rooms",
        "criteria": {"tasks_completed": 20},
        "icon": "✅",
        "tier": "bronze",
        "points": 50
    },
    {
        "id": "productivity_pro",
        "name": "Productivity Pro",
        "description": "Completed 50 tasks in council rooms",
        "criteria": {"tasks_completed": 50},
        "icon": "🚀",
        "tier": "silver",
        "points": 150
    },
    {
        "id": "facilitator",
        "name": "Facilitator",
        "description": "Became a facilitator in a council room",
        "criteria": {"became_facilitator": 1},
        "icon": "🎤",
        "tier": "silver",
        "points": 100
    },
    {
        "id": "first_invite",
        "name": "Networker",
        "description": "Invited first member to a council room",
        "criteria": {"members_invited": 1},
        "icon": "📨",
        "tier": "bronze",
        "points": 25
    },
    {
        "id": "community_builder",
        "name": "Community Builder",
        "description": "Invited 10 members to council rooms",
        "criteria": {"members_invited": 10},
        "icon": "🌟",
        "tier": "gold",
        "points": 200
    },
    {
        "id": "meeting_host",
        "name": "Meeting Host",
        "description": "Hosted first meeting",
        "criteria": {"meetings_hosted": 1},
        "icon": "📹",
        "tier": "bronze",
        "points": 25
    },
    {
        "id": "presenter",
        "name": "Presenter",
        "description": "Hosted 10 meetings",
        "criteria": {"meetings_hosted": 10},
        "icon": "🎬",
        "tier": "silver",
        "points": 150
    }
]

# Achievement tiers with colors
ACHIEVEMENT_TIERS = {
    "bronze": {"color": "#CD7F32", "label": "Bronze", "multiplier": 1},
    "silver": {"color": "#C0C0C0", "label": "Silver", "multiplier": 2},
    "gold": {"color": "#FFD700", "label": "Gold", "multiplier": 3}
}


@router.get("/achievements")
async def get_achievements(current_user: dict = Depends(get_current_user)):
    """Get all achievements with user progress (including council room achievements)"""
    achievements = [
        {"id": "first_connection", "name": "First Connection", "criteria": {"connections": 1}, "icon": "🤝", "tier": "bronze", "points": 25},
        {"id": "connector_10", "name": "Connector", "criteria": {"connections": 10}, "icon": "🔗", "tier": "silver", "points": 75},
        {"id": "first_solution", "name": "Problem Solver", "criteria": {"solutions": 1}, "icon": "💡", "tier": "bronze", "points": 50},
        {"id": "solutions_5", "name": "Thought Leader", "criteria": {"solutions": 5}, "icon": "🧠", "tier": "silver", "points": 150},
        {"id": "week_streak", "name": "Week Warrior", "criteria": {"streak": 7}, "icon": "🔥", "tier": "bronze", "points": 50},
        {"id": "month_streak", "name": "Monthly Master", "criteria": {"streak": 30}, "icon": "⭐", "tier": "gold", "points": 200},
        {"id": "sector_bridge", "name": "Sector Bridge", "criteria": {"sectors": 7}, "icon": "🌉", "tier": "gold", "points": 500},
    ] + COUNCIL_ROOM_ACHIEVEMENTS
    
    user = await db.users.find_one({"id": current_user["id"]})
    completed_ids = set(user.get("badges", []))
    
    user_achievements = []
    for achievement in achievements:
        criteria = achievement.get("criteria", {})
        key = list(criteria.keys())[0] if criteria else ""
        target = list(criteria.values())[0] if criteria else 0
        
        # Get progress based on criteria type
        if key == "connections":
            progress = user.get("connections_count", 0)
        elif key == "solutions":
            progress = user.get("solutions_count", 0)
        elif key == "rooms_created":
            progress = user.get("council_rooms_created", 0)
        elif key == "teams_leaded":
            progress = user.get("teams_leaded", 0)
        elif key == "decisions_created":
            progress = user.get("decisions_created", 0)
        elif key == "unanimous_votes":
            progress = user.get("unanimous_votes", 0)
        elif key == "milestones_completed":
            progress = user.get("milestones_completed", 0)
        elif key == "tasks_completed":
            progress = user.get("council_room_tasks_completed", 0)
        elif key == "became_facilitator":
            progress = user.get("times_became_facilitator", 0)
        elif key == "members_invited":
            progress = user.get("members_invited", 0)
        elif key == "meetings_hosted":
            progress = user.get("meetings_hosted", 0)
        elif key == "streak":
            progress = user.get("login_streak", 0)
        elif key == "sectors":
            progress = len(user.get("connected_sectors", []))
        else:
            progress = 0
        
        is_completed = achievement["id"] in completed_ids
        
        user_achievements.append({
            "id": achievement["id"],
            "name": achievement["name"],
            "description": achievement.get("description", ""),
            "icon": achievement.get("icon", "🏆"),
            "tier": achievement.get("tier", "bronze"),
            "points": achievement.get("points", 0),
            "progress": progress,
            "target": target,
            "completed": is_completed,
            "percentage": min(100, int(progress / target * 100)) if target > 0 else (100 if is_completed else 0)
        })
    
    return {"achievements": user_achievements}


@router.get("/achievements/categories")
async def get_achievement_categories():
    """Get achievement categories and tiers"""
    return {
        "categories": [
            {
                "id": "connections",
                "name": "Connections",
                "icon": "🤝",
                "achievements": [a for a in COUNCIL_ROOM_ACHIEVEMENTS if "connection" in a.get("id", "")]
            },
            {
                "id": "council_rooms",
                "name": "Council Rooms",
                "icon": "🏠",
                "achievements": [a for a in COUNCIL_ROOM_ACHIEVEMENTS if "room" in a.get("id", "") or "facilitator" in a.get("id", "")]
            },
            {
                "id": "teams",
                "name": "Teams",
                "icon": "👥",
                "achievements": [a for a in COUNCIL_ROOM_ACHIEVEMENTS if "team" in a.get("id", "")]
            },
            {
                "id": "decisions",
                "name": "Decisions",
                "icon": "⚖️",
                "achievements": [a for a in COUNCIL_ROOM_ACHIEVEMENTS if "decision" in a.get("id", "") or "consensus" in a.get("id", "")]
            },
            {
                "id": "tasks",
                "name": "Tasks",
                "icon": "✅",
                "achievements": [a for a in COUNCIL_ROOM_ACHIEVEMENTS if "task" in a.get("id", "") or "milestone" in a.get("id", "")]
            }
        ],
        "tiers": ACHIEVEMENT_TIERS
    }


@router.get("/achievements/{achievement_id}")
async def get_achievement_details(
    achievement_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get details of a specific achievement"""
    all_achievements = [
        {"id": "first_connection", "name": "First Connection", "criteria": {"connections": 1}, "icon": "🤝", "tier": "bronze", "points": 25},
        {"id": "connector_10", "name": "Connector", "criteria": {"connections": 10}, "icon": "🔗", "tier": "silver", "points": 75},
        {"id": "first_solution", "name": "Problem Solver", "criteria": {"solutions": 1}, "icon": "💡", "tier": "bronze", "points": 50},
        {"id": "solutions_5", "name": "Thought Leader", "criteria": {"solutions": 5}, "icon": "🧠", "tier": "silver", "points": 150},
        {"id": "week_streak", "name": "Week Warrior", "criteria": {"streak": 7}, "icon": "🔥", "tier": "bronze", "points": 50},
        {"id": "month_streak", "name": "Monthly Master", "criteria": {"streak": 30}, "icon": "⭐", "tier": "gold", "points": 200},
        {"id": "sector_bridge", "name": "Sector Bridge", "criteria": {"sectors": 7}, "icon": "🌉", "tier": "gold", "points": 500},
    ] + COUNCIL_ROOM_ACHIEVEMENTS
    
    achievement = next((a for a in all_achievements if a["id"] == achievement_id), None)
    if not achievement:
        raise HTTPException(status_code=404, detail="Achievement not found")
    
    user = await db.users.find_one({"id": current_user["id"]})
    completed_ids = set(user.get("badges", []))
    is_completed = achievement_id in completed_ids
    
    return {
        **achievement,
        "completed": is_completed,
        "tier_info": ACHIEVEMENT_TIERS.get(achievement.get("tier", "bronze"))
    }


async def check_and_award_achievements(user_id: str, activity_type: str) -> list:
    """Check and award achievements based on user activity"""
    from core.notifications import create_notification
    
    user = await db.users.find_one({"id": user_id})
    if not user:
        return []
    
    completed_badges = set(user.get("badges", []))
    new_achievements = []
    
    # Get user's activity stats
    stats = {
        "connections_count": user.get("connections_count", 0),
        "solutions_count": user.get("solutions_count", 0),
        "council_rooms_created": user.get("council_rooms_created", 0),
        "teams_leaded": user.get("teams_leaded", 0),
        "decisions_created": user.get("decisions_created", 0),
        "unanimous_votes": user.get("unanimous_votes", 0),
        "milestones_completed": user.get("milestones_completed", 0),
        "council_room_tasks_completed": user.get("council_room_tasks_completed", 0),
        "times_became_facilitator": user.get("times_became_facilitator", 0),
        "members_invited": user.get("members_invited", 0),
        "meetings_hosted": user.get("meetings_hosted", 0),
        "login_streak": user.get("login_streak", 0),
        "connected_sectors": user.get("connected_sectors", [])
    }
    
    # Check each achievement
    for achievement in COUNCIL_ROOM_ACHIEVEMENTS:
        if achievement["id"] in completed_badges:
            continue  # Already earned
        
        criteria = achievement.get("criteria", {})
        key = list(criteria.keys())[0] if criteria else ""
        target = list(criteria.values())[0] if criteria else 0
        
        # Get current progress
        if key in stats:
            progress = stats[key] if not isinstance(stats[key], list) else len(stats[key])
        else:
            progress = 0
        
        # Check if earned
        if progress >= target:
            # Award achievement
            completed_badges.add(achievement["id"])
            new_achievements.append(achievement)
            
            # Award points
            points = achievement.get("points", 0)
            if points > 0:
                await award_points(user_id, f"achievement_{achievement['id']}", points)
            
            # Create notification
            await create_notification(
                user_id=user_id,
                notif_type="achievement",
                title=f"🏆 Achievement Unlocked: {achievement['name']}",
                message=f"{achievement.get('icon', '🏆')} {achievement.get('description', '')} +{points} points!",
                link="/profile/achievements"
            )
    
    # Update user's badges if new achievements earned
    if new_achievements:
        await db.users.update_one(
            {"id": user_id},
            {"$addToSet": {"badges": {"$each": [a["id"] for a in new_achievements]}}}
        )
    
    return new_achievements


@router.post("/achievements/check")
async def check_achievements(
    activity_type: str,
    current_user: dict = Depends(get_current_user)
):
    """Manually trigger achievement check after an activity"""
    new_achievements = await check_and_award_achievements(current_user["id"], activity_type)
    
    if new_achievements:
        return {
            "message": "New achievements unlocked!",
            "achievements": [{
                "id": a["id"],
                "name": a["name"],
                "icon": a.get("icon", "🏆"),
                "points": a.get("points", 0),
                "tier": a.get("tier", "bronze")
            } for a in new_achievements]
        }
    
    return {"message": "No new achievements", "achievements": []}


@router.get("/achievements/user/{user_id}")
async def get_user_achievements(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get another user's public achievements"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "full_name": 1, "badges": 1})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    all_achievements = [
        {"id": "first_connection", "name": "First Connection", "icon": "🤝", "tier": "bronze"},
        {"id": "connector_10", "name": "Connector", "icon": "🔗", "tier": "silver"},
        {"id": "first_solution", "name": "Problem Solver", "icon": "💡", "tier": "bronze"},
        {"id": "solutions_5", "name": "Thought Leader", "icon": "🧠", "tier": "silver"},
        {"id": "week_streak", "name": "Week Warrior", "icon": "🔥", "tier": "bronze"},
        {"id": "month_streak", "name": "Monthly Master", "icon": "⭐", "tier": "gold"},
        {"id": "sector_bridge", "name": "Sector Bridge", "icon": "🌉", "tier": "gold"},
    ] + COUNCIL_ROOM_ACHIEVEMENTS
    
    user_badges = set(user.get("badges", []))
    earned = [a for a in all_achievements if a["id"] in user_badges]
    
    return {
        "user_id": user_id,
        "user_name": user.get("full_name"),
        "achievements": earned,
        "total_earned": len(earned)
    }


# ==================== NOTIFICATION DIGESTS ====================

@router.get("/notifications/digest")
async def get_notification_digest(
    period: str = "daily",
    current_user: dict = Depends(get_current_user)
):
    """Get notification digest"""
    now = datetime.now(timezone.utc)
    
    if period == "daily":
        start = now - timedelta(days=1)
    else:
        start = now - timedelta(days=7)
    
    notifications = await db.notifications.find({
        "user_id": current_user["id"],
        "created_at": {"$gte": start.isoformat()}
    }).sort("created_at", -1).to_list(50)
    
    by_type = {}
    for n in notifications:
        ntype = n.get("notif_type", "other")
        by_type[ntype] = by_type.get(ntype, 0) + 1
    
    unread = len([n for n in notifications if not n.get("read")])
    
    return {"total": len(notifications), "unread": unread, "by_type": by_type}


# ==================== PERSONAL IMPACT ====================

@router.get("/impact")
async def get_personal_impact(
    days: int = 30,
    current_user: dict = Depends(get_current_user)
):
    """Personal impact dashboard"""
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    user_id = current_user["id"]
    
    connections = await db.connections.count_documents({
        "$or": [
            {"requester_id": user_id, "status": "accepted", "accepted_at": {"$gte": start.isoformat()}},
            {"target_id": user_id, "status": "accepted", "accepted_at": {"$gte": start.isoformat()}}
        ]
    })
    
    solutions = await db.solutions.count_documents({"created_by": user_id, "created_at": {"$gte": start.isoformat()}})
    contributions = await db.contributions.count_documents({"user_id": user_id, "created_at": {"$gte": start.isoformat()}})
    
    points_log = await db.impact_points_log.find({"profile_id": user_id, "earned_at": {"$gte": start.isoformat()}}).to_list(100)
    points_earned = sum(p.get("points_earned", 0) for p in points_log)
    
    return {
        "period_days": days,
        "connections_made": connections,
        "solutions_posted": solutions,
        "project_contributions": contributions,
        "points_earned": points_earned,
        "impact_score": (connections * 2) + (solutions * 5) + (contributions * 3)
    }


# ==================== SHOUTOUTS ====================

@router.post("/shoutout")
async def give_shoutout(
    user_id: str,
    message: str,
    current_user: dict = Depends(get_current_user)
):
    """Give a public shoutout"""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot shoutout yourself")
    
    target = await db.users.find_one({"id": user_id})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    
    shoutout = {
        "id": str(uuid.uuid4()),
        "from_user_id": current_user["id"],
        "from_name": current_user["full_name"],
        "to_user_id": user_id,
        "message": message,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.shoutouts.insert_one(shoutout)
    
    await award_points(current_user["id"], 5, "shoutout_given", f"Gave shoutout to {target['full_name']}")
    await award_points(user_id, 10, "shoutout_received", f"Received shoutout from {current_user['full_name']}")
    
    await create_notification(
        user_id=user_id,
        notif_type="shoutout",
        title="You're Awesome!",
        message=f"{current_user['full_name']} gave you a shoutout!"
    )
    
    return {"message": "Shoutout given!", "shoutout": shoutout}


@router.get("/shoutouts")
async def get_shoutouts(limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get recent shoutouts"""
    shoutouts = await db.shoutouts.find({}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    return {"shoutouts": shoutouts}