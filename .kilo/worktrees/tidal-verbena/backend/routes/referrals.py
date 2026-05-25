"""
Referral System for GCN
Tracks invitations and rewards users for growing the network
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from datetime import datetime, timezone
from typing import Optional
import uuid
import hashlib
import secrets

from core.database import db
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points

router = APIRouter(prefix="/referrals", tags=["Referrals"])


def generate_referral_code(user_id: str) -> str:
    """Generate a unique referral code for a user"""
    # Create a short, memorable code
    hash_input = f"{user_id}-{secrets.token_hex(4)}"
    short_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:8].upper()
    return f"GCN-{short_hash}"


@router.get("/my-code")
async def get_my_referral_code(current_user: dict = Depends(get_current_user)):
    """Get or create user's referral code"""
    user_id = current_user["id"]
    
    # Check if user already has a referral code
    referral = await db.referrals.find_one({"user_id": user_id}, {"_id": 0})
    
    if not referral:
        # Create new referral code
        code = generate_referral_code(user_id)
        
        # Ensure uniqueness
        while await db.referrals.find_one({"code": code}):
            code = generate_referral_code(user_id)
        
        referral = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "code": code,
            "total_referrals": 0,
            "successful_referrals": 0,
            "pending_referrals": 0,
            "total_points_earned": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.referrals.insert_one(referral)
        referral.pop("_id", None)
    
    # Get referral link
    base_url = "https://gcn-leaders-1.preview.emergentagent.com"
    referral["referral_link"] = f"{base_url}/join?ref={referral['code']}"
    
    return referral


@router.get("/stats")
async def get_referral_stats(current_user: dict = Depends(get_current_user)):
    """Get detailed referral statistics"""
    user_id = current_user["id"]
    
    referral = await db.referrals.find_one({"user_id": user_id}, {"_id": 0})
    if not referral:
        return {
            "total_referrals": 0,
            "successful_referrals": 0,
            "pending_referrals": 0,
            "total_points_earned": 0,
            "referred_users": [],
            "rewards": []
        }
    
    # Get list of referred users
    referred_users = await db.referral_tracking.find(
        {"referrer_id": user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    # Enrich with user info
    for ref in referred_users:
        user = await db.users.find_one(
            {"id": ref["referred_id"]},
            {"_id": 0, "password_hash": 0, "full_name": 1, "sector": 1, "created_at": 1}
        )
        if user:
            ref["user"] = user
    
    # Get rewards earned
    rewards = await db.referral_rewards.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("awarded_at", -1).to_list(20)
    
    return {
        **referral,
        "referred_users": referred_users,
        "rewards": rewards
    }


@router.post("/validate/{code}")
async def validate_referral_code(code: str):
    """Validate a referral code (used during registration)"""
    referral = await db.referrals.find_one({"code": code.upper()}, {"_id": 0})
    
    if not referral:
        raise HTTPException(status_code=404, detail="Invalid referral code")
    
    # Get referrer info
    referrer = await db.users.find_one(
        {"id": referral["user_id"]},
        {"_id": 0, "password_hash": 0, "full_name": 1, "sector": 1}
    )
    
    return {
        "valid": True,
        "code": code.upper(),
        "referrer": referrer
    }


@router.post("/track")
async def track_referral(
    referred_id: str,
    code: str,
    background_tasks: BackgroundTasks
):
    """Track a successful referral (called after registration)"""
    referral = await db.referrals.find_one({"code": code.upper()})
    
    if not referral:
        raise HTTPException(status_code=404, detail="Invalid referral code")
    
    referrer_id = referral["user_id"]
    
    # Check if already tracked
    existing = await db.referral_tracking.find_one({
        "referrer_id": referrer_id,
        "referred_id": referred_id
    })
    
    if existing:
        return {"message": "Referral already tracked"}
    
    # Create tracking record
    tracking = {
        "id": str(uuid.uuid4()),
        "referrer_id": referrer_id,
        "referred_id": referred_id,
        "code": code.upper(),
        "status": "pending",  # pending -> completed when referred user completes profile
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.referral_tracking.insert_one(tracking)
    
    # Update referral stats
    await db.referrals.update_one(
        {"user_id": referrer_id},
        {
            "$inc": {"total_referrals": 1, "pending_referrals": 1},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # Notify referrer
    background_tasks.add_task(
        create_notification,
        user_id=referrer_id,
        notif_type="referral_signup",
        title="New Referral!",
        message="Someone signed up using your referral link!",
        link="/referrals"
    )
    
    return {"message": "Referral tracked", "tracking_id": tracking["id"]}


@router.post("/complete/{referred_id}")
async def complete_referral(
    referred_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Complete a referral when referred user finishes onboarding
    
    Awards double-sided rewards:
    - Referrer: 100 points + milestone bonuses
    - Referred: 50 points + "New Leader" badge
    """
    # Find pending referral
    tracking = await db.referral_tracking.find_one({
        "referred_id": referred_id,
        "status": "pending"
    })
    
    if not tracking:
        return {"message": "No pending referral found"}
    
    referrer_id = tracking["referrer_id"]
    
    # Update tracking status
    await db.referral_tracking.update_one(
        {"id": tracking["id"]},
        {
            "$set": {
                "status": "completed",
                "completed_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )

    # Update referral stats
    await db.referrals.update_one(
        {"user_id": referrer_id},
        {
            "$inc": {
                "successful_referrals": 1,
                "pending_referrals": -1
            },
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # ==================== REFERREWARD ====================
    # Award points to referrer
    referrer_points = 100  # Base points for successful referral
    await award_points(referrer_id, referrer_points, "referral_success", f"Referral completed: {referred_id}")
    
    # Update total points in referral record
    await db.referrals.update_one(
        {"user_id": referrer_id},
        {"$inc": {"total_points_earned": referrer_points}}
    )
    
    # Check for milestone rewards
    referral = await db.referrals.find_one({"user_id": referrer_id})
    successful = referral.get("successful_referrals", 0)
    
    # Milestone rewards
    milestones = {
        3: {"badge": "Connector", "points": 250, "description": "Invited 3 leaders"},
        10: {"badge": "Ambassador", "points": 500, "description": "Invited 10 leaders"},
        25: {"badge": "Champion", "points": 1000, "description": "Invited 25 leaders"},
        50: {"badge": "Luminary", "points": 2500, "description": "Invited 50 leaders"},
        100: {"badge": "Founding Circle", "points": 5000, "description": "Invited 100 leaders"}
    }
    
    if successful in milestones:
        milestone = milestones[successful]
        
        # Create reward record
        reward = {
            "id": str(uuid.uuid4()),
            "user_id": referrer_id,
            "milestone": successful,
            "badge": milestone["badge"],
            "points": milestone["points"],
            "description": milestone["description"],
            "awarded_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.referral_rewards.insert_one(reward)
        
        # Award bonus points
        await award_points(referrer_id, milestone["points"], "referral_milestone", milestone["description"])
        
        # Add badge to user
        await db.users.update_one(
            {"id": referrer_id},
            {"$addToSet": {"badges": milestone["badge"]}}
        )
        
        # Notify referrer
        background_tasks.add_task(
            create_notification,
            user_id=referrer_id,
            notif_type="referral_milestone",
            title=f"🏆 Achievement Unlocked: {milestone['badge']}!",
            message=f"You've {milestone['description']}! +{milestone['points']} bonus points",
            link="/referrals"
        )
    else:
        # Regular notification to referrer
        background_tasks.add_task(
            create_notification,
            user_id=referrer_id,
            notif_type="referral_completed",
            title="Referral Completed!",
            message=f"Your referral completed their profile! +{referrer_points} points",
            link="/referrals"
        )
    
    # ==================== DOUBLE-SIDED REWARDS: Referred User ====================
    # Award points to referred user (50 points for joining)
    referred_points = 50
    await award_points(referred_id, referred_points, "referral_joined", f"Joined via referral from {referrer_id}")
    
    # Add "New Leader" badge to referred user
    await db.users.update_one(
        {"id": referred_id},
        {"$addToSet": {"badges": "new_leader"}}
    )
    
    # Notify referred user
    background_tasks.add_task(
        create_notification,
        user_id=referred_id,
        notif_type="referred_signup",
        title="🎉 Welcome to GCN!",
        message=f"You joined via a leader's referral! +{referred_points} points and New Leader badge",
        link="/onboarding"
    )
    
    return {
        "message": "Referral completed",
        "referrer_points_awarded": referrer_points,
        "referred_points_awarded": referred_points
    }


@router.get("/leaderboard")
async def get_referral_leaderboard(limit: int = 20):
    """Get top referrers"""
    pipeline = [
        {"$match": {"successful_referrals": {"$gt": 0}}},
        {"$sort": {"successful_referrals": -1}},
        {"$limit": limit},
        {"$lookup": {
            "from": "users",
            "localField": "user_id",
            "foreignField": "id",
            "as": "user"
        }},
        {"$unwind": "$user"},
        {"$project": {
            "_id": 0,
            "user_id": 1,
            "successful_referrals": 1,
            "total_points_earned": 1,
            "user.full_name": 1,
            "user.sector": 1
        }}
    ]
    
    leaderboard = await db.referrals.aggregate(pipeline).to_list(limit)
    
    return {"leaderboard": leaderboard}


# ==================== VIRAL SHARING FEATURES ====================


@router.post("/share/{content_type}/{content_id}")
async def track_share(
    content_type: str,  # "profile", "solution", "event", "post", "council_room"
    content_id: str,
    platform: str,  # "twitter", "linkedin", "facebook", "email", "whatsapp"
    current_user: dict = Depends(get_current_user)
):
    """Track when users share GCN content externally"""
    share_record = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "content_type": content_type,
        "content_id": content_id,
        "platform": platform,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.referral_shares.insert_one(share_record)
    
    # Award points for sharing (5 points per share)
    await award_points(current_user["id"], 5, "content_shared", f"Shared {content_type}:{content_id}")
    
    # Generate shareable link based on content type
    share_links = {
        "profile": f"https://gcn-leaders-1.preview.emergentagent.com/public-profile/{content_id}",
        "solution": f"https://gcn-leaders-1.preview.emergentagent.com/solutions/{content_id}",
        "event": f"https://gcn-leaders-1.preview.emergentagent.com/events/{content_id}",
        "post": f"https://gcn-leaders-1.preview.emergentagent.com/feed",
        "council_room": f"https://gcn-leaders-1.preview.emergentagent.com/council-rooms/{content_id}"
    }
    
    return {
        "message": "Share tracked",
        "share_link": share_links.get(content_type, ""),
        "points_awarded": 5
    }


@router.get("/network-gap")
async def get_network_gap_analysis(current_user: dict = Depends(get_current_user)):
    """Analyze missing connections across 7 sectors (A-G)"""
    user_sector = current_user.get("sector", "B")
    
    # All 7 sectors
    all_sectors = ["A", "B", "C", "D", "E", "F", "G"]
    
    # Get user's current connections with their sectors
    connections_query = {
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }
    connections = await db.connections.find(connections_query).to_list(500)
    
    connected_sectors = set()
    for conn in connections:
        other_id = conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        other_user = await db.users.find_one({"id": other_id}, {"sector": 1})
        if other_user and other_user.get("sector"):
            connected_sectors.add(other_user["sector"])
    
    # Add user's own sector
    connected_sectors.add(user_sector)
    
    # Find missing sectors
    missing_sectors = [s for s in all_sectors if s not in connected_sectors]
    
    # Get leaders in missing sectors for recommendations
    recommendations = []
    for sector in missing_sectors[:3]:  # Top 3 missing sectors
        leaders = await db.users.find(
            {"sector": sector, "id": {"$ne": current_user["id"]}},
            {"_id": 0, "password_hash": 0}
        ).limit(5).to_list(5)
        recommendations.extend(leaders)
    
    # Calculate network bridge score (percentage of sectors connected)
    bridge_score = int(len(connected_sectors) / len(all_sectors) * 100)
    
    return {
        "user_sector": user_sector,
        "connected_sectors": list(connected_sectors),
        "missing_sectors": missing_sectors,
        "bridge_score": bridge_score,
        "recommendations": recommendations,
        "achievement": "Sector Bridge" if bridge_score >= 100 else f"{bridge_score}% to Sector Bridge"
    }


@router.post("/sector-bridge")
async def claim_sector_bridge(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Claim Sector Bridge achievement when all 7 sectors connected"""
    # Get network gap analysis
    all_sectors = ["A", "B", "C", "D", "E", "F", "G"]
    
    connections_query = {
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }
    connections = await db.connections.find(connections_query).to_list(500)
    
    connected_sectors = set([current_user.get("sector", "B")])
    for conn in connections:
        other_id = conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        other_user = await db.users.find_one({"id": other_id}, {"sector": 1})
        if other_user and other_user.get("sector"):
            connected_sectors.add(other_user["sector"])
    
    if len(connected_sectors) >= 7:
        # Award Sector Bridge achievement
        await award_points(current_user["id"], 500, "sector_bridge", "Connected across all 7 sectors")
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$addToSet": {"badges": "sector_bridge"}}
        )
        
        background_tasks.add_task(
            create_notification,
            user_id=current_user["id"],
            notif_type="achievement",
            title="🌉 Sector Bridge Achieved!",
            message="You've connected with leaders from all 7 sectors! +500 points",
            link="/network"
        )
        
        return {"message": "Sector Bridge achieved!", "points_awarded": 500}
    else:
        return {
            "message": f"Need {7 - len(connected_sectors)} more sectors to unlock",
            "current_sectors": list(connected_sectors),
            "needed": 7
        }
