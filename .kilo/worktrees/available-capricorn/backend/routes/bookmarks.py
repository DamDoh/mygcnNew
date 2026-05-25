"""
Bookmarks and Engagement Features for GCN
Save content, streaks, and activity tracking
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(prefix="/bookmarks", tags=["Bookmarks"])


@router.get("")
async def get_bookmarks(
    content_type: Optional[str] = None,  # "solution", "event", "post", "council_room", "profile"
    current_user: dict = Depends(get_current_user)
):
    """Get user's bookmarked content"""
    query = {"user_id": current_user["id"]}
    
    if content_type:
        query["content_type"] = content_type
    
    bookmarks = await db.bookmarks.find(query, {"_id": 0}).sort("created_at", -1).to_list(50)
    
    # Enrich with content details
    for bookmark in bookmarks:
        content = None
        ct = bookmark.get("content_type")
        if ct == "solution":
            content = await db.solutions.find_one({"id": bookmark["content_id"]}, {"_id": 0, "title": 1, "sector": 1})
        elif ct == "event":
            content = await db.events.find_one({"id": bookmark["content_id"]}, {"_id": 0, "title": 1, "date": 1, "sector": 1})
        elif ct == "post":
            content = await db.feed_posts.find_one({"id": bookmark["content_id"]}, {"_id": 0, "content": 1, "author_name": 1})
        elif ct == "council_room":
            content = await db.council_rooms.find_one({"id": bookmark["content_id"]}, {"_id": 0, "title": 1, "sector": 1})
        elif ct == "profile":
            content = await db.users.find_one({"id": bookmark["content_id"]}, {"_id": 0, "full_name": 1, "sector": 1, "headline": 1})
        
        if content:
            bookmark["content"] = content
    
    return {"bookmarks": bookmarks}


@router.post("/{content_type}/{content_id}")
async def add_bookmark(
    content_type: str,
    content_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Bookmark content"""
    # Verify content exists
    content_exists = False
    if content_type == "solution":
        content_exists = await db.solutions.find_one({"id": content_id}) is not None
    elif content_type == "event":
        content_exists = await db.events.find_one({"id": content_id}) is not None
    elif content_type == "post":
        content_exists = await db.feed_posts.find_one({"id": content_id}) is not None
    elif content_type == "council_room":
        content_exists = await db.council_rooms.find_one({"id": content_id}) is not None
    elif content_type == "profile":
        content_exists = await db.users.find_one({"id": content_id}) is not None
    
    if not content_exists:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check if already bookmarked
    existing = await db.bookmarks.find_one({
        "user_id": current_user["id"],
        "content_type": content_type,
        "content_id": content_id
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already bookmarked")
    
    bookmark = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "content_type": content_type,
        "content_id": content_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.bookmarks.insert_one(bookmark)
    
    return {"message": "Bookmarked successfully"}


@router.delete("/{content_type}/{content_id}")
async def remove_bookmark(
    content_type: str,
    content_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove bookmark"""
    result = await db.bookmarks.delete_one({
        "user_id": current_user["id"],
        "content_type": content_type,
        "content_id": content_id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    return {"message": "Bookmark removed"}


@router.get("/streaks")
async def get_streaks(current_user: dict = Depends(get_current_user)):
    """Get user's engagement streaks"""
    user_id = current_user["id"]
    now = datetime.now(timezone.utc)
    
    # Get last 30 days of activity
    activity_by_date = {}
    
    # Feed posts in last 30 days
    posts = await db.feed_posts.find({
        "author_id": user_id,
        "created_at": {"$gte": (now - timedelta(days=30)).isoformat()}
    }).to_list(100)
    
    for post in posts:
        date = post["created_at"][:10]
        activity_by_date[date] = activity_by_date.get(date, 0) + 1
    
    # Connections made
    connections = await db.connections.find({
        "$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"target_id": user_id, "status": "accepted"}
        ],
        "accepted_at": {"$gte": (now - timedelta(days=30)).isoformat()}
    }).to_list(100)
    
    for conn in connections:
        if conn.get("accepted_at"):
            date = conn["accepted_at"][:10]
            activity_by_date[date] = activity_by_date.get(date, 0) + 1
    
    # Calculate current streak
    current_streak = 0
    check_date = now
    while True:
        date_str = check_date.strftime("%Y-%m-%d")
        if date_str in activity_by_date and activity_by_date[date_str] > 0:
            current_streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    
    # Calculate longest streak
    longest_streak = 0
    temp_streak = 0
    for i in range(30):
        date_str = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        if date_str in activity_by_date and activity_by_date[date_str] > 0:
            temp_streak += 1
            longest_streak = max(longest_streak, temp_streak)
        else:
            temp_streak = 0
    
    # Check for milestone rewards
    streak_badges = []
    if current_streak >= 7 and "week_warrior" not in current_user.get("badges", []):
        streak_badges.append("week_warrior")
    if current_streak >= 30 and "month_master" not in current_user.get("badges", []):
        streak_badges.append("month_master")
    
    if streak_badges:
        await db.users.update_one(
            {"id": user_id},
            {"$addToSet": {"badges": {"$each": streak_badges}}}
        )
    
    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "last_activity_date": max(activity_by_date.keys()) if activity_by_date else None,
        "activity_count": sum(activity_by_date.values()),
        "badges_earned": streak_badges
    }


@router.get("/activity")
async def get_activity_summary(
    days: int = 7,
    current_user: dict = Depends(get_current_user)
):
    """Get user's activity summary"""
    user_id = current_user["id"]
    now = datetime.now(timezone.utc)
    start_date = now - timedelta(days=days)
    
    # Count activities
    posts = await db.feed_posts.count_documents({
        "author_id": user_id,
        "created_at": {"$gte": start_date.isoformat()}
    })
    
    connections = await db.connections.count_documents({
        "$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"target_id": user_id, "status": "accepted"}
        ],
        "accepted_at": {"$gte": start_date.isoformat()}
    })
    
    events = await db.event_rsvps.count_documents({
        "user_id": user_id,
        "status": "attended",
        "created_at": {"$gte": start_date.isoformat()}
    })
    
    solutions = await db.solutions.count_documents({
        "created_by": user_id,
        "created_at": {"$gte": start_date.isoformat()}
    })
    
    council_rooms = await db.council_members.count_documents({
        "user_id": user_id,
        "joined_at": {"$gte": start_date.isoformat()}
    })
    
    return {
        "period_days": days,
        "posts": posts,
        "connections": connections,
        "events": events,
        "solutions": solutions,
        "council_rooms": council_rooms,
        "total_actions": posts + connections + events + solutions + council_rooms
    }


@router.get("/saved-searches")
async def get_saved_searches(current_user: dict = Depends(get_current_user)):
    """Get user's saved searches"""
    searches = await db.saved_searches.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    return {"searches": searches}


@router.post("/saved-searches")
async def save_search(
    query: str,
    search_type: str,  # "leaders", "solutions", "events", "council_rooms"
    name: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Save a search query"""
    search = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "query": query,
        "search_type": search_type,
        "name": name or query[:50],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.saved_searches.insert_one(search)
    
    return {"search": {k: v for k, v in search.items() if k != "_id"}}


@router.delete("/saved-searches/{search_id}")
async def delete_saved_search(
    search_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a saved search"""
    result = await db.saved_searches.delete_one({
        "id": search_id,
        "user_id": current_user["id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Saved search not found")
    
    return {"message": "Saved search deleted"}