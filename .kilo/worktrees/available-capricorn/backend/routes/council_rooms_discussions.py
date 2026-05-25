"""
Council Rooms Discussion Threads Routes
Threaded discussions tied to specific agenda items or action plans
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Discussions"])


# ============== DISCUSSION THREADS ==============

@router.get("/council-rooms/{room_id}/discussions")
async def get_discussions(
    room_id: str,
    action_item_id: Optional[str] = None,
    agenda_item_id: Optional[str] = None,
    subgroup_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all discussion threads in a council room, optionally filtered"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "discussions": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussions = room.get("discussions", [])
    
    # Filter by action_item_id if provided
    if action_item_id:
        discussions = [d for d in discussions if d.get("action_item_id") == action_item_id]
    
    # Filter by agenda_item_id if provided
    if agenda_item_id:
        discussions = [d for d in discussions if d.get("agenda_item_id") == agenda_item_id]
    
    # Filter by subgroup_id if provided
    if subgroup_id:
        discussions = [d for d in discussions if d.get("subgroup_id") == subgroup_id]
    
    # Add reply count and last activity
    for discussion in discussions:
        discussion["reply_count"] = len(discussion.get("replies", []))
        
        # Get last activity
        replies = discussion.get("replies", [])
        if replies:
            last_reply = max(replies, key=lambda r: r.get("created_at", ""))
            discussion["last_activity_at"] = last_reply.get("created_at")
            discussion["last_activity_by"] = last_reply.get("created_by_name")
        else:
            discussion["last_activity_at"] = discussion.get("created_at")
            discussion["last_activity_by"] = discussion.get("created_by_name")
    
    # Sort by pinned first, then by last activity
    discussions.sort(key=lambda x: (not x.get("is_pinned"), x.get("last_activity_at", "")), reverse=True)
    
    return {"discussions": discussions}


@router.get("/council-rooms/{room_id}/discussions/{thread_id}")
async def get_discussion_thread(
    room_id: str,
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific discussion thread with all replies"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    # Enrich replies with user details
    for reply in discussion.get("replies", []):
        user = await db.users.find_one(
            {"id": reply.get("created_by")},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        if user:
            reply["user_avatar"] = user.get("avatar_url")
    
    # Enrich creator
    creator = await db.users.find_one(
        {"id": discussion.get("created_by")},
        {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
    )
    if creator:
        discussion["creator_avatar"] = creator.get("avatar_url")
    
    return discussion


@router.post("/council-rooms/{room_id}/discussions")
async def create_discussion(
    room_id: str,
    discussion_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    thread_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    discussion = {
        "id": thread_id,
        "room_id": room_id,
        "title": discussion_data.get("title"),
        "content": discussion_data.get("content"),
        "action_item_id": discussion_data.get("action_item_id"),  # Optional link to action item
        "agenda_item_id": discussion_data.get("agenda_item_id"),  # Optional link to agenda item
        "subgroup_id": discussion_data.get("subgroup_id"),  # Optional link to subgroup
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now,
        "updated_at": now,
        "likes": [],
        "replies": [],
        "is_pinned": False,
        "is_locked": False,
        "tags": discussion_data.get("tags", []),
        "mentions": discussion_data.get("mentions", []),
        "view_count": 0
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"discussions": discussion}}
    )
    
    # Award points
    await award_points(current_user["id"], "discussion_started", 10)
    
    # Send notifications to mentioned users
    if discussion_data.get("mentions"):
        for user_id in discussion_data["mentions"]:
            from core.notifications import create_notification
            await create_notification(
                user_id=user_id,
                notif_type="council_mention",
                title="Mentioned in Discussion",
                message=f"{current_user.get('full_name')} mentioned you in: {discussion_data.get('title')}",
                link=f"/council-rooms/{room_id}?tab=discussions&thread={thread_id}",
                related_id=thread_id
            )
    
    return {k: v for k, v in discussion.items() if k != "_id"}


@router.patch("/council-rooms/{room_id}/discussions/{thread_id}")
async def update_discussion(
    room_id: str,
    thread_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    # Check permissions - creator or leader/facilitator can update
    can_update = discussion.get("created_by") == current_user["id"] or \
                 (current_member and current_member["role"] in ["leader", "facilitator"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this discussion")
    
    # Build update fields
    allowed_fields = ["title", "content", "is_pinned", "is_locked", "tags"]
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    for field in allowed_fields:
        if field in update_data:
            update_fields[f"discussions.$.{field}"] = update_data[field]
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$set": update_fields}
    )
    
    return {"message": "Discussion updated"}


@router.delete("/council-rooms/{room_id}/discussions/{thread_id}")
async def delete_discussion(
    room_id: str,
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    # Only creator or leader can delete
    can_delete = discussion.get("created_by") == current_user["id"] or \
                 (current_member and current_member["role"] == "leader")
    
    if not can_delete:
        raise HTTPException(status_code=403, detail="Not authorized to delete this discussion")
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"discussions": {"id": thread_id}}}
    )
    
    return {"message": "Discussion deleted"}


# ============== REPLIES ==============

@router.post("/council-rooms/{room_id}/discussions/{thread_id}/reply")
async def reply_to_discussion(
    room_id: str,
    thread_id: str,
    reply_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a reply to a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    # Check if locked
    if discussion.get("is_locked"):
        raise HTTPException(status_code=400, detail="This discussion is locked")
    
    reply_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    reply = {
        "id": reply_id,
        "content": reply_data.get("content"),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now,
        "likes": [],
        "mentions": reply_data.get("mentions", [])
    }
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {
            "$push": {"discussions.$.replies": reply},
            "$set": {"discussions.$.updated_at": now}
        }
    )
    
    # Award points
    await award_points(current_user["id"], "discussion_reply", 5)
    
    # Send notifications
    # Notify discussion creator and previous repliers
    recipients = {discussion.get("created_by")}
    for r in discussion.get("replies", []):
        recipients.add(r.get("created_by"))
    recipients.discard(current_user["id"])  # Don't notify self
    
    if recipients:
        from core.notifications import create_notification
        for user_id in recipients:
            await create_notification(
                user_id=user_id,
                notif_type="discussion_reply",
                title="New Reply",
                message=f"{current_user.get('full_name')} replied to: {discussion.get('title')}",
                link=f"/council-rooms/{room_id}?tab=discussions&thread={thread_id}",
                related_id=thread_id
            )
    
    return {k: v for k, v in reply.items() if k != "_id"}


@router.delete("/council-rooms/{room_id}/discussions/{thread_id}/replies/{reply_id}")
async def delete_reply(
    room_id: str,
    thread_id: str,
    reply_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a reply from a discussion"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    # Find reply
    reply = None
    for r in discussion.get("replies", []):
        if r.get("id") == reply_id:
            reply = r
            break
    
    if not reply:
        raise HTTPException(status_code=404, detail="Reply not found")
    
    # Check permissions - creator of reply or leader/facilitator can delete
    can_delete = reply.get("created_by") == current_user["id"] or \
                 (current_member and current_member["role"] in ["leader", "facilitator"])
    
    if not can_delete:
        raise HTTPException(status_code=403, detail="Not authorized to delete this reply")
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$pull": {"discussions.$.replies": {"id": reply_id}}}
    )
    
    return {"message": "Reply deleted"}


# ============== LIKES ==============

@router.post("/council-rooms/{room_id}/discussions/{thread_id}/like")
async def like_discussion(
    room_id: str,
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Like a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    user_id = current_user["id"]
    
    # Check if already liked
    discussion = room.get("discussions", [{}])[0]
    if user_id in discussion.get("likes", []):
        raise HTTPException(status_code=400, detail="Already liked")
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$push": {"discussions.$.likes": user_id}}
    )
    
    return {"message": "Liked", "likes_count": len(discussion.get("likes", [])) + 1}


@router.delete("/council-rooms/{room_id}/discussions/{thread_id}/like")
async def unlike_discussion(
    room_id: str,
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Unlike a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$pull": {"discussions.$.likes": current_user["id"]}}
    )
    
    return {"message": "Unliked", "likes_count": len(discussion.get("likes", [])) - 1}


@router.post("/council-rooms/{room_id}/discussions/{thread_id}/replies/{reply_id}/like")
async def like_reply(
    room_id: str,
    thread_id: str,
    reply_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Like a reply in a discussion"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    user_id = current_user["id"]
    
    # Find reply and check if already liked
    discussion = room.get("discussions", [{}])[0]
    reply = next((r for r in discussion.get("replies", []) if r.get("id") == reply_id), None)
    
    if not reply:
        raise HTTPException(status_code=404, detail="Reply not found")
    
    if user_id in reply.get("likes", []):
        raise HTTPException(status_code=400, detail="Already liked")
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id, "discussions.replies.id": reply_id},
        {"$push": {"discussions.$.replies.$.likes": user_id}}
    )
    
    return {"message": "Liked"}


# ============== POLLS ==============

@router.post("/council-rooms/{room_id}/discussions/{thread_id}/poll")
async def create_poll(
    room_id: str,
    thread_id: str,
    poll_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a poll within a discussion thread"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can create polls")
    
    import uuid
    poll_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    options = []
    for opt_text in poll_data.get("options", []):
        options.append({
            "id": str(uuid.uuid4()),
            "text": opt_text,
            "votes": []
        })
    
    poll = {
        "id": poll_id,
        "question": poll_data.get("question"),
        "options": options,
        "poll_type": poll_data.get("poll_type", "single"),  # single, multiple
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "is_active": True,
        "ends_at": poll_data.get("ends_at"),  # Optional end time
        "show_results": poll_data.get("show_results", "after_vote"),
        "voters": [],
        "created_at": now
    }
    
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$set": {"discussions.$.poll": poll}}
    )
    
    return {k: v for k, v in poll.items() if k != "_id"}


@router.post("/council-rooms/{room_id}/discussions/{thread_id}/poll/vote")
async def vote_on_poll(
    room_id: str,
    thread_id: str,
    vote_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Vote on a poll in a discussion"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "discussions.id": thread_id},
        {"_id": 0, "members": 1, "discussions.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Discussion not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    discussion = room.get("discussions", [{}])[0]
    poll = discussion.get("poll")
    
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    
    if not poll.get("is_active"):
        raise HTTPException(status_code=400, detail="Poll is closed")
    
    # Check if poll has ended
    if poll.get("ends_at"):
        ends_at = datetime.fromisoformat(poll["ends_at"].replace("Z", "+00:00"))
        if ends_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Poll has ended")
    
    user_id = current_user["id"]
    option_ids = vote_data.get("option_ids", [])
    
    # Handle single vs multiple choice
    poll_type = poll.get("poll_type", "single")
    if poll_type == "single" and len(option_ids) > 1:
        raise HTTPException(status_code=400, detail="Single choice poll - select only one option")
    
    # Add votes
    for option_id in option_ids:
        await db.council_rooms.update_one(
            {"id": room_id, "discussions.id": thread_id, "discussions.poll.options.id": option_id},
            {"$addToSet": {"discussions.$.poll.options.$.votes": user_id}}
        )
    
    # Track voter
    await db.council_rooms.update_one(
        {"id": room_id, "discussions.id": thread_id},
        {"$addToSet": {"discussions.$.poll.voters": user_id}}
    )
    
    # Award points
    await award_points(current_user["id"], "poll_voted", 3)
    
    return {"message": "Vote recorded"}


# ============== SEARCH ==============

@router.get("/council-rooms/{room_id}/discussions/search")
async def search_discussions(
    room_id: str,
    q: str,
    current_user: dict = Depends(get_current_user)
):
    """Search discussions in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Search in discussions
    discussions = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "discussions": 1}
    )
    
    query = q.lower()
    results = []
    
    if discussions and discussions.get("discussions"):
        for d in discussions["discussions"]:
            # Search in title, content, and tags
            if (query in d.get("title", "").lower() or 
                query in d.get("content", "").lower() or
                any(query in tag.lower() for tag in d.get("tags", []))):
                results.append({
                    "id": d.get("id"),
                    "title": d.get("title"),
                    "content": d.get("content"),
                    "created_by_name": d.get("created_by_name"),
                    "created_at": d.get("created_at"),
                    "reply_count": len(d.get("replies", []))
                })
    
    return {"results": results, "query": q}