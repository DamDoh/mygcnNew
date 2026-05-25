"""
Interest Circles / Communities Routes for GCN
Micro-communities around topics, skills, and interests
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points

router = APIRouter(prefix="/circles", tags=["Interest Circles"])

# Circle categories
CIRCLE_CATEGORIES = [
    "sustainability",
    "leadership",
    "innovation",
    "healthcare",
    "education",
    "technology",
    "social_impact",
    "policy",
    "arts_culture",
    "economic_development"
]


@router.get("")
async def get_circles(
    category: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get list of interest circles"""
    query = {}
    
    if category:
        query["category"] = category
    if search:
        # Security: Sanitize search to prevent NoSQL injection
        import re
        sanitized = re.sub(r'[\$\{\}\[\]]', '', search)
        query["$or"] = [
            {"name": {"$regex": sanitized, "$options": "i"}},
            {"description": {"$regex": sanitized, "$options": "i"}}
        ]
    
    circles = await db.circles.find(query, {"_id": 0}).limit(limit).to_list(limit)
    
    # Get user's joined circles
    user_circles = await db.circle_members.find(
        {"user_id": current_user["id"]}
    ).to_list(100)
    user_circle_ids = set(m["circle_id"] for m in user_circles)
    
    # Enrich circles with member count and join status
    for circle in circles:
        member_count = await db.circle_members.count_documents({"circle_id": circle["id"]})
        circle["member_count"] = member_count
        circle["is_member"] = circle["id"] in user_circle_ids
    
    return {"circles": circles}


@router.post("")
async def create_circle(
    name: str,
    description: str,
    category: str,
    is_private: bool = False,
    current_user: dict = Depends(get_current_user)
):
    """Create a new interest circle"""
    if category not in CIRCLE_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {', '.join(CIRCLE_CATEGORIES)}")
    
    circle_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    circle = {
        "id": circle_id,
        "name": name,
        "description": description,
        "category": category,
        "is_private": is_private,
        "created_by": current_user["id"],
        "creator_name": current_user["full_name"],
        "created_at": now,
        "member_count": 1,
        "post_count": 0
    }
    
    await db.circles.insert_one(circle)
    
    # Add creator as first member
    member = {
        "id": str(uuid.uuid4()),
        "circle_id": circle_id,
        "user_id": current_user["id"],
        "role": "admin",
        "joined_at": now
    }
    await db.circle_members.insert_one(member)
    
    # Award points for creating circle
    await award_points(current_user["id"], 25, "circle_created", f"Created circle: {name}")
    
    return {"circle": {k: v for k, v in circle.items() if k != "_id"}}


@router.get("/{circle_id}")
async def get_circle(circle_id: str, current_user: dict = Depends(get_current_user)):
    """Get circle details"""
    circle = await db.circles.find_one({"id": circle_id}, {"_id": 0})
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    # Get member count
    member_count = await db.circle_members.count_documents({"circle_id": circle_id})
    circle["member_count"] = member_count
    
    # Check if user is member
    membership = await db.circle_members.find_one({
        "circle_id": circle_id,
        "user_id": current_user["id"]
    })
    circle["is_member"] = membership is not None
    
    # Get recent members
    recent_members = await db.circle_members.find(
        {"circle_id": circle_id}
    ).sort("joined_at", -1).limit(10).to_list(10)
    
    member_ids = [m["user_id"] for m in recent_members]
    members_data = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "password_hash": 0, "full_name": 1, "sector": 1, "avatar_url": 1}
    ).to_list(len(member_ids))
    
    circle["recent_members"] = members_data
    
    return {"circle": circle}


@router.post("/{circle_id}/join")
async def join_circle(circle_id: str, current_user: dict = Depends(get_current_user)):
    """Join an interest circle"""
    circle = await db.circles.find_one({"id": circle_id})
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    # Check if already member
    existing = await db.circle_members.find_one({
        "circle_id": circle_id,
        "user_id": current_user["id"]
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already a member")
    
    now = datetime.now(timezone.utc).isoformat()
    member = {
        "id": str(uuid.uuid4()),
        "circle_id": circle_id,
        "user_id": current_user["id"],
        "role": "member",
        "joined_at": now
    }
    await db.circle_members.insert_one(member)
    
    # Update member count
    await db.circles.update_one(
        {"id": circle_id},
        {"$inc": {"member_count": 1}}
    )
    
    # Award points
    await award_points(current_user["id"], 10, "circle_joined", f"Joined circle: {circle['name']}")
    
    # Notify circle admin
    await create_notification(
        user_id=circle["created_by"],
        notif_type="new_circle_member",
        title="New Member",
        message=f"{current_user['full_name']} joined your circle: {circle['name']}",
        link=f"/circles/{circle_id}"
    )
    
    return {"message": "Joined circle successfully"}


@router.post("/{circle_id}/leave")
async def leave_circle(circle_id: str, current_user: dict = Depends(get_current_user)):
    """Leave an interest circle"""
    circle = await db.circles.find_one({"id": circle_id})
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    # Check if member
    existing = await db.circle_members.find_one({
        "circle_id": circle_id,
        "user_id": current_user["id"]
    })
    if not existing:
        raise HTTPException(status_code=400, detail="Not a member")
    
    # Don't allow leaving if only admin
    if existing.get("role") == "admin":
        member_count = await db.circle_members.count_documents({"circle_id": circle_id})
        if member_count <= 1:
            raise HTTPException(status_code=400, detail="Cannot leave - you're the only member")
    
    await db.circle_members.delete_one({"id": existing["id"]})
    
    # Update member count
    await db.circles.update_one(
        {"id": circle_id},
        {"$inc": {"member_count": -1}}
    )
    
    return {"message": "Left circle successfully"}


@router.get("/{circle_id}/posts")
async def get_circle_posts(
    circle_id: str,
    skip: int = 0,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get posts in a circle"""
    # Check membership
    membership = await db.circle_members.find_one({
        "circle_id": circle_id,
        "user_id": current_user["id"]
    })
    
    circle = await db.circles.find_one({"id": circle_id}, {"_id": 0})
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    # If private, only members can see posts
    if circle.get("is_private") and not membership:
        raise HTTPException(status_code=403, detail="Only members can view posts")
    
    posts = await db.circle_posts.find(
        {"circle_id": circle_id}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with author info
    author_ids = list(set(p["author_id"] for p in posts))
    authors = await db.users.find(
        {"id": {"$in": author_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(len(author_ids))
    author_map = {a["id"]: a for a in authors}
    
    for post in posts:
        post["author"] = author_map.get(post["author_id"], {})
    
    return {"posts": posts}


@router.post("/{circle_id}/posts")
async def create_circle_post(
    circle_id: str,
    content: str,
    current_user: dict = Depends(get_current_user)
):
    """Create a post in a circle"""
    # Check membership
    membership = await db.circle_members.find_one({
        "circle_id": circle_id,
        "user_id": current_user["id"]
    })
    
    circle = await db.circles.find_one({"id": circle_id})
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    if not membership:
        raise HTTPException(status_code=403, detail="Must be a member to post")
    
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    post = {
        "id": post_id,
        "circle_id": circle_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "content": content,
        "created_at": now,
        "likes": 0,
        "comments": 0
    }
    
    await db.circle_posts.insert_one(post)
    
    # Update post count
    await db.circles.update_one(
        {"id": circle_id},
        {"$inc": {"post_count": 1}}
    )
    
    # Award points
    await award_points(current_user["id"], 5, "circle_post", f"Posted in: {circle['name']}")
    
    return {"post": {k: v for k, v in post.items() if k != "_id"}}


@router.get("/my")
async def get_my_circles(current_user: dict = Depends(get_current_user)):
    """Get circles the current user is a member of"""
    memberships = await db.circle_members.find(
        {"user_id": current_user["id"]}
    ).to_list(100)
    
    circle_ids = [m["circle_id"] for m in memberships]
    
    if not circle_ids:
        return {"circles": []}
    
    circles = await db.circles.find(
        {"id": {"$in": circle_ids}},
        {"_id": 0}
    ).to_list(len(circle_ids))
    
    # Add role info
    membership_map = {m["circle_id"]: m for m in memberships}
    for circle in circles:
        circle["role"] = membership_map[circle["id"]].get("role", "member")
    
    return {"circles": circles}