"""
Council Rooms Subgroups Routes
Create and manage subgroups/committees within council rooms
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Subgroups"])


# ============== SUBGROUPS CRUD ==============

@router.post("/council-rooms/{room_id}/subgroups")
async def create_subgroup(
    room_id: str,
    subgroup_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new subgroup within a council room"""
    # Verify room exists and user is member
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if user is leader or facilitator
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can create subgroups")
    
    subgroup_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    subgroup = {
        "id": subgroup_id,
        "room_id": room_id,
        "name": subgroup_data.get("name"),
        "description": subgroup_data.get("description", ""),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "members": [current_user["id"]],  # Creator is automatically a member
        "lead": subgroup_data.get("lead"),  # Optional lead user_id
        "created_at": now,
        "updated_at": now,
        "status": "active"
    }
    
    # Add to room document
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"subgroups": subgroup}}
    )
    
    # Award points for creating a subgroup
    await award_points(current_user["id"], "subgroup_created", 15)
    
    return {k: v for k, v in subgroup.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/subgroups")
async def get_subgroups(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all subgroups in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    subgroups = room.get("subgroups", [])
    
    # Enrich with member details
    for subgroup in subgroups:
        member_details = []
        for user_id in subgroup.get("members", []):
            user = await db.users.find_one(
                {"id": user_id},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
            )
            if user:
                member_details.append({
                    "user_id": user["id"],
                    "full_name": user.get("full_name"),
                    "avatar_url": user.get("avatar_url")
                })
        
        # Get lead user details
        lead_details = None
        if subgroup.get("lead"):
            lead_user = await db.users.find_one(
                {"id": subgroup["lead"]},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
            )
            if lead_user:
                lead_details = {
                    "user_id": lead_user["id"],
                    "full_name": lead_user.get("full_name"),
                    "avatar_url": lead_user.get("avatar_url")
                }
        
        subgroup["member_details"] = member_details
        subgroup["lead_details"] = lead_details
        subgroup["member_count"] = len(subgroup.get("members", []))
    
    return {"subgroups": subgroups}


@router.get("/council-rooms/{room_id}/subgroups/{subgroup_id}")
async def get_subgroup(
    room_id: str,
    subgroup_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific subgroup"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "subgroups.id": subgroup_id},
        {"_id": 0, "members": 1, "subgroups.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    subgroup = room.get("subgroups", [{}])[0]
    
    # Enrich with member details
    member_details = []
    for user_id in subgroup.get("members", []):
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "email": 1}
        )
        if user:
            member_details.append({
                "user_id": user["id"],
                "full_name": user.get("full_name"),
                "avatar_url": user.get("avatar_url"),
                "email": user.get("email")
            })
    
    # Get lead user details
    lead_details = None
    if subgroup.get("lead"):
        lead_user = await db.users.find_one(
            {"id": subgroup["lead"]},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        if lead_user:
            lead_details = {
                "user_id": lead_user["id"],
                "full_name": lead_user.get("full_name"),
                "avatar_url": lead_user.get("avatar_url")
            }
    
    subgroup["member_details"] = member_details
    subgroup["lead_details"] = lead_details
    subgroup["member_count"] = len(subgroup.get("members", []))
    
    return subgroup


@router.patch("/council-rooms/{room_id}/subgroups/{subgroup_id}")
async def update_subgroup(
    room_id: str,
    subgroup_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a subgroup's details"""
    # Verify room exists
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if user is leader/facilitator or subgroup lead
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    # Get subgroup
    subgroup = next((s for s in room.get("subgroups", []) if s.get("id") == subgroup_id), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    # Check permissions: leader/facilitator or subgroup lead can update
    can_update = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (subgroup.get("lead") == current_user["id"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this subgroup")
    
    # Build update fields
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    allowed_fields = ["name", "description", "lead"]
    for field in allowed_fields:
        if field in update_data:
            update_fields[f"subgroups.$.{field}"] = update_data[field]
    
    await db.council_rooms.update_one(
        {"id": room_id, "subgroups.id": subgroup_id},
        {"$set": update_fields}
    )
    
    return {"message": "Subgroup updated"}


@router.delete("/council-rooms/{room_id}/subgroups/{subgroup_id}")
async def delete_subgroup(
    room_id: str,
    subgroup_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a subgroup"""
    # Verify room exists
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader/facilitator can delete subgroups
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can delete subgroups")
    
    # Remove subgroup
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"subgroups": {"id": subgroup_id}}}
    )
    
    # Update member subgroup assignments
    await db.council_rooms.update_one(
        {"id": room_id, "members.subgroup_id": subgroup_id},
        {"$unset": {"members.$.subgroup_id": ""}}
    )
    
    return {"message": "Subgroup deleted"}


# ============== SUBGROUP MEMBERS ==============

@router.post("/council-rooms/{room_id}/subgroups/{subgroup_id}/members")
async def add_subgroup_member(
    room_id: str,
    subgroup_id: str,
    member_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a member to a subgroup"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get subgroup
    subgroup = next((s for s in room.get("subgroups", []) if s.get("id") == subgroup_id), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    user_id = member_data.get("user_id")
    
    # Check permissions: leader/facilitator or subgroup lead can add members
    can_add = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
              (subgroup.get("lead") == current_user["id"])
    
    if not can_add:
        raise HTTPException(status_code=403, detail="Not authorized to add members to this subgroup")
    
    # Verify user is a room member
    room_member = next((m for m in room.get("members", []) if m.get("user_id") == user_id), None)
    if not room_member:
        raise HTTPException(status_code=400, detail="User is not a member of this council room")
    
    # Check if already in subgroup
    if user_id in subgroup.get("members", []):
        raise HTTPException(status_code=400, detail="User is already in this subgroup")
    
    # Add to subgroup
    await db.council_rooms.update_one(
        {"id": room_id, "subgroups.id": subgroup_id},
        {"$push": {"subgroups.$.members": user_id}}
    )
    
    # Also update member's subgroup_id in the main members array
    await db.council_rooms.update_one(
        {"id": room_id, "members.user_id": user_id},
        {"$set": {"members.$.subgroup_id": subgroup_id}}
    )
    
    return {"message": "Member added to subgroup", "subgroup_id": subgroup_id}


@router.delete("/council-rooms/{room_id}/subgroups/{subgroup_id}/members/{user_id}")
async def remove_subgroup_member(
    room_id: str,
    subgroup_id: str,
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a member from a subgroup"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get subgroup
    subgroup = next((s for s in room.get("subgroups", []) if s.get("id") == subgroup_id), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    # Check permissions: leader/facilitator or subgroup lead or self-removal
    can_remove = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (subgroup.get("lead") == current_user["id"]) or \
                 (user_id == current_user["id"])
    
    if not can_remove:
        raise HTTPException(status_code=403, detail="Not authorized to remove members from this subgroup")
    
    # Cannot remove the lead
    if user_id == subgroup.get("lead"):
        raise HTTPException(status_code=400, detail="Cannot remove the subgroup lead. Transfer lead first.")
    
    # Remove from subgroup
    await db.council_rooms.update_one(
        {"id": room_id, "subgroups.id": subgroup_id},
        {"$pull": {"subgroups.$.members": user_id}}
    )
    
    # Clear member's subgroup_id
    await db.council_rooms.update_one(
        {"id": room_id, "members.user_id": user_id},
        {"$unset": {"members.$.subgroup_id": ""}}
    )
    
    return {"message": "Member removed from subgroup"}


# ============== SUBGROUP INVITES ==============

@router.post("/council-rooms/{room_id}/subgroups/{subgroup_id}/invite")
async def create_subgroup_invite(
    room_id: str,
    subgroup_id: str,
    invite_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Generate an invite link for a subgroup"""
    import secrets
    
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get subgroup
    subgroup = next((s for s in room.get("subgroups", []) if s.get("id") == subgroup_id), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    # Check permissions
    can_invite = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (subgroup.get("lead") == current_user["id"])
    
    if not can_invite:
        raise HTTPException(status_code=403, detail="Not authorized to invite members to this subgroup")
    
    # Generate simple invite code
    expires_in_hours = invite_data.get("expires_in_hours", 72)
    invite_code = secrets.token_urlsafe(16)
    
    # Store invite code (in a real system, would use a dedicated collection)
    # For now, we'll embed the info in the code format
    invite_record = {
        "code": invite_code,
        "type": "subgroup_join",
        "room_id": room_id,
        "subgroup_id": subgroup_id,
        "subgroup_name": subgroup.get("name"),
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=expires_in_hours)).isoformat()
    }
    
    # Could store in a dedicated collection, but for now return the code
    return {
        "invite_code": invite_code,
        "subgroup_id": subgroup_id,
        "subgroup_name": subgroup.get("name"),
        "expires_in_hours": expires_in_hours,
        "join_url": f"/join-subgroup?code={invite_code}"
    }


# ============== SUBGROUP DISCUSSIONS ==============

@router.get("/council-rooms/{room_id}/subgroups/{subgroup_id}/discussions")
async def get_subgroup_discussions(
    room_id: str,
    subgroup_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get discussions specific to a subgroup"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get subgroup
    subgroup = next((s for m in room.get("subgroups", []) if s.get("id") == subgroup_id for s in room.get("subgroups", [])), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    # Check if user is in this subgroup
    if current_user["id"] not in subgroup.get("members", []) and current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not a member of this subgroup")
    
    # Get subgroup-specific discussions from room
    discussions = [
        d for d in room.get("discussions", [])
        if d.get("subgroup_id") == subgroup_id
    ]
    
    return {"discussions": discussions}


@router.post("/council-rooms/{room_id}/subgroups/{subgroup_id}/discussions")
async def create_subgroup_discussion(
    room_id: str,
    subgroup_id: str,
    discussion_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a discussion in a subgroup"""
    import uuid
    
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "subgroups": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get subgroup
    subgroup = next((s for s in room.get("subgroups", []) if s.get("id") == subgroup_id), None)
    if not subgroup:
        raise HTTPException(status_code=404, detail="Subgroup not found")
    
    # Check if user is in this subgroup
    if current_user["id"] not in subgroup.get("members", []) and current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not a member of this subgroup")
    
    discussion_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    discussion = {
        "id": discussion_id,
        "room_id": room_id,
        "subgroup_id": subgroup_id,
        "title": discussion_data.get("title"),
        "content": discussion_data.get("content"),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "created_at": now,
        "updated_at": now,
        "likes": [],
        "replies": [],
        "is_pinned": False,
        "is_locked": False,
        "tags": discussion_data.get("tags", [])
    }
    
    # Add to room
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"discussions": discussion}}
    )
    
    return {k: v for k, v in discussion.items() if k != "_id"}