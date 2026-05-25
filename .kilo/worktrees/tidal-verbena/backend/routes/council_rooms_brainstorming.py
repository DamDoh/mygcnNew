"""
Council Rooms Brainstorming Routes
Idea boards with voting for collaborative brainstorming sessions
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Brainstorming"])


# ============== BRAINSTORMING BOARDS ==============

@router.post("/council-rooms/{room_id}/brainstorming")
async def create_brainstorm_board(
    room_id: str,
    board_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new brainstorming board for idea generation"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    board = {
        "id": board_id,
        "room_id": room_id,
        "title": board_data.get("title"),
        "description": board_data.get("description", ""),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now,
        "is_active": True,
        "is_archived": False,
        "ideas": [],
        "allow_voting": board_data.get("allow_voting", True),
        "allow_comments": board_data.get("allow_comments", True),
        "max_votes_per_user": board_data.get("max_votes_per_user", 5),
        "visibility": board_data.get("visibility", "members")  # members, room_leaders, specific_users
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"brainstorming_boards": board}}
    )
    
    # Award points
    await award_points(current_user["id"], "brainstorm_board_created", 20)
    
    return {k: v for k, v in board.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/brainstorming")
async def get_brainstorm_boards(
    room_id: str,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all brainstorming boards in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "brainstorming_boards": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    boards = room.get("brainstorming_boards", [])
    
    # Filter by status if provided
    if status == "active":
        boards = [b for b in boards if b.get("is_active") and not b.get("is_archived")]
    elif status == "archived":
        boards = [b for b in boards if b.get("is_archived")]
    elif status == "inactive":
        boards = [b for b in boards if not b.get("is_active")]
    
    # Enrich with stats
    for board in boards:
        board["idea_count"] = len(board.get("ideas", []))
        board["total_votes"] = sum(len(idea.get("votes", [])) for idea in board.get("ideas", []))
        board["top_ideas"] = sorted(
            board.get("ideas", []),
            key=lambda x: len(x.get("votes", [])),
            reverse=True
        )[:3]
    
    return {"brainstorming_boards": boards}


@router.get("/council-rooms/{room_id}/brainstorming/{board_id}")
async def get_brainstorm_board(
    room_id: str,
    board_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific brainstorming board with all ideas"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    # Add user vote status to each idea
    user_id = current_user["id"]
    for idea in board.get("ideas", []):
        idea["has_voted"] = user_id in idea.get("votes", [])
        idea["user_vote_index"] = idea.get("votes", []).index(user_id) if user_id in idea.get("votes", []) else -1
    
    # Sort by votes
    board["ideas"] = sorted(
        board.get("ideas", []),
        key=lambda x: len(x.get("votes", [])),
        reverse=True
    )
    
    return board


@router.patch("/council-rooms/{room_id}/brainstorming/{board_id}")
async def update_brainstorm_board(
    room_id: str,
    board_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update brainstorming board settings"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "brainstorming_boards": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get board
    board = next((b for b in room.get("brainstorming_boards", []) if b.get("id") == board_id), None)
    if not board:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    # Check permissions - creator or leader/facilitator can update
    can_update = board.get("created_by") == current_user["id"] or \
                 (current_member and current_member["role"] in ["leader", "facilitator"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this board")
    
    # Build update fields
    allowed_fields = ["title", "description", "is_active", "is_archived", 
                      "allow_voting", "allow_comments", "max_votes_per_user", "visibility"]
    update_fields = {}
    for field in allowed_fields:
        if field in update_data:
            update_fields[f"brainstorming_boards.$.{field}"] = update_data[field]
    
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"$set": update_fields}
    )
    
    return {"message": "Board updated"}


@router.delete("/council-rooms/{room_id}/brainstorming/{board_id}")
async def delete_brainstorm_board(
    room_id: str,
    board_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a brainstorming board"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "brainstorming_boards": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get board
    board = next((b for b in room.get("brainstorming_boards", []) if b.get("id") == board_id), None)
    if not board:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    # Only creator or leader can delete
    can_delete = board.get("created_by") == current_user["id"] or \
                (current_member and current_member["role"] == "leader")
    
    if not can_delete:
        raise HTTPException(status_code=403, detail="Not authorized to delete this board")
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"brainstorming_boards": {"id": board_id}}}
    )
    
    return {"message": "Board deleted"}


# ============== IDEAS ==============

@router.post("/council-rooms/{room_id}/brainstorming/{board_id}/ideas")
async def add_idea(
    room_id: str,
    board_id: str,
    idea_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add an idea to a brainstorming board"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    # Check if board is active
    if not board.get("is_active") or board.get("is_archived"):
        raise HTTPException(status_code=400, detail="This board is not accepting new ideas")
    
    idea_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    idea = {
        "id": idea_id,
        "text": idea_data.get("text"),
        "description": idea_data.get("description", ""),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now,
        "votes": [],  # Array of user_ids who voted
        "comments": [],
        "is_implemented": False,
        "tags": idea_data.get("tags", [])
    }
    
    # Add idea to board
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"$push": {"brainstorming_boards.$.ideas": idea}}
    )
    
    # Award points for contributing an idea
    await award_points(current_user["id"], "brainstorm_idea_added", 5)
    
    return {k: v for k, v in idea.items() if k != "_id"}


@router.delete("/council-rooms/{room_id}/brainstorming/{board_id}/ideas/{idea_id}")
async def delete_idea(
    room_id: str,
    board_id: str,
    idea_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an idea from a brainstorming board"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    idea = next((i for i in board.get("ideas", []) if i.get("id") == idea_id), None)
    
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    # Only creator or leader/facilitator can delete
    can_delete = idea.get("created_by") == current_user["id"] or \
                 (current_member and current_member["role"] in ["leader", "facilitator"])
    
    if not can_delete:
        raise HTTPException(status_code=403, detail="Not authorized to delete this idea")
    
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"$pull": {"brainstorming_boards.$.ideas": {"id": idea_id}}}
    )
    
    return {"message": "Idea deleted"}


# ============== VOTING ==============

@router.post("/council-rooms/{room_id}/brainstorming/{board_id}/ideas/{idea_id}/vote")
async def vote_for_idea(
    room_id: str,
    board_id: str,
    idea_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Vote for an idea on a brainstorming board"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    if not board.get("allow_voting"):
        raise HTTPException(status_code=400, detail="Voting is not allowed on this board")
    
    # Find idea
    idea = next((i for i in board.get("ideas", []) if i.get("id") == idea_id), None)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    # Check if user already voted
    user_id = current_user["id"]
    if user_id in idea.get("votes", []):
        raise HTTPException(status_code=400, detail="You have already voted for this idea")
    
    # Check max votes limit
    max_votes = board.get("max_votes_per_user", 5)
    user_votes = sum(1 for i in board.get("ideas", []) if user_id in i.get("votes", []))
    if user_votes >= max_votes:
        raise HTTPException(status_code=400, detail=f"Maximum votes ({max_votes}) reached")
    
    # Add vote
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id, "brainstorming_boards.ideas.id": idea_id},
        {"$push": {"brainstorming_boards.$.ideas.$.votes": user_id}}
    )
    
    return {"message": "Vote recorded", "votes_count": len(idea.get("votes", [])) + 1}


@router.delete("/council-rooms/{room_id}/brainstorming/{board_id}/ideas/{idea_id}/vote")
async def remove_vote(
    room_id: str,
    board_id: str,
    idea_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove vote from an idea"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    # Find idea
    idea = next((i for i in board.get("ideas", []) if i.get("id") == idea_id), None)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    # Remove vote
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id, "brainstorming_boards.ideas.id": idea_id},
        {"$pull": {"brainstorming_boards.$.ideas.$.votes": current_user["id"]}}
    )
    
    return {"message": "Vote removed", "votes_count": len(idea.get("votes", [])) - 1}


# ============== COMMENTS ==============

@router.post("/council-rooms/{room_id}/brainstorming/{board_id}/ideas/{idea_id}/comments")
async def add_comment(
    room_id: str,
    board_id: str,
    idea_id: str,
    comment_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a comment to an idea"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    if not board.get("allow_comments"):
        raise HTTPException(status_code=400, detail="Comments are not allowed on this board")
    
    # Find idea
    idea = next((i for i in board.get("ideas", []) if i.get("id") == idea_id), None)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    comment_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    comment = {
        "id": comment_id,
        "text": comment_data.get("text"),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now
    }
    
    # Add comment
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id, "brainstorming_boards.ideas.id": idea_id},
        {"$push": {"brainstorming_boards.$.ideas.$.comments": comment}}
    )
    
    return {k: v for k, v in comment.items() if k != "_id"}


# ============== IDEA STATUS ==============

@router.patch("/council-rooms/{room_id}/brainstorming/{board_id}/ideas/{idea_id}/status")
async def update_idea_status(
    room_id: str,
    board_id: str,
    idea_id: str,
    status_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update idea implementation status (mark as implemented, etc.)"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can update idea status")
    
    board = room.get("brainstorming_boards", [{}])[0]
    
    # Find idea
    idea = next((i for i in board.get("ideas", []) if i.get("id") == idea_id), None)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    is_implemented = status_data.get("is_implemented", False)
    
    await db.council_rooms.update_one(
        {"id": room_id, "brainstorming_boards.id": board_id, "brainstorming_boards.ideas.id": idea_id},
        {"$set": {"brainstorming_boards.$.ideas.$.is_implemented": is_implemented}}
    )
    
    if is_implemented:
        # Award points to idea creator
        await award_points(idea.get("created_by"), "idea_implemented", 30)
    
    return {"message": "Idea status updated", "is_implemented": is_implemented}


# ============== BOARD STATS ==============

@router.get("/council-rooms/{room_id}/brainstorming/{board_id}/stats")
async def get_board_stats(
    room_id: str,
    board_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get statistics for a brainstorming board"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "brainstorming_boards.id": board_id},
        {"_id": 0, "members": 1, "brainstorming_boards.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Brainstorming board not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    board = room.get("brainstorming_boards", [{}])[0]
    ideas = board.get("ideas", [])
    
    # Calculate stats
    total_ideas = len(ideas)
    total_votes = sum(len(idea.get("votes", [])) for idea in ideas)
    implemented_count = sum(1 for idea in ideas if idea.get("is_implemented"))
    
    # Top ideas by votes
    top_ideas = sorted(
        [{"id": i.get("id"), "text": i.get("text"), "votes": len(i.get("votes", []))} for i in ideas],
        key=lambda x: x["votes"],
        reverse=True
    )[:5]
    
    # Most active contributors
    contributor_counts = {}
    for idea in ideas:
        creator = idea.get("created_by")
        contributor_counts[creator] = contributor_counts.get(creator, 0) + 1
    
    top_contributors = sorted(contributor_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Get user details for top contributors
    contributors_with_details = []
    for user_id, idea_count in top_contributors:
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "full_name": 1, "avatar_url": 1})
        if user:
            contributors_with_details.append({
                "user_id": user_id,
                "user_name": user.get("full_name"),
                "avatar_url": user.get("avatar_url"),
                "ideas_count": idea_count
            })
    
    return {
        "board_id": board_id,
        "board_title": board.get("title"),
        "stats": {
            "total_ideas": total_ideas,
            "total_votes": total_votes,
            "implemented_ideas": implemented_count,
            "average_votes_per_idea": round(total_votes / total_ideas, 1) if total_ideas > 0 else 0,
            "implementation_rate": round((implemented_count / total_ideas * 100), 1) if total_ideas > 0 else 0
        },
        "top_ideas": top_ideas,
        "top_contributors": contributors_with_details
    }