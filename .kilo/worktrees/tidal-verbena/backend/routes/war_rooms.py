"""
War Rooms Routes for GCN Backend
Handles War Rooms, messages, and milestones
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid
import asyncio
import secrets

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points
from core.websocket import ws_manager
from models.schemas import WarRoomCreate, MilestoneCreate

router = APIRouter(tags=["War Rooms"])


# ============== WAR ROOMS ==============

@router.post("/war-rooms")
async def create_war_room(room: WarRoomCreate, current_user: dict = Depends(get_current_user)):
    """Create a new War Room"""
    room_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Generate a room encryption key (base64 encoded random bytes)
    encryption_key = secrets.token_urlsafe(32)  # 256-bit key
    
    room_doc = {
        "id": room_id,
        "title": room.title,
        "event_id": room.event_id,
        "solution_id": room.solution_id,
        "status": "active",
        "created_by": current_user["id"],
        "created_at": now,
        "members": [{"user_id": current_user["id"], "role": "lead", "joined_at": now}],
        "messages": [],
        "milestones": [],
        "encryption_key": encryption_key  # Shared room key for E2E encryption
    }
    
    await db.war_rooms.insert_one(room_doc)
    return {k: v for k, v in room_doc.items() if k != "_id"}


@router.get("/war-rooms")
async def get_war_rooms(current_user: dict = Depends(get_current_user)):
    """Get user's war rooms"""
    rooms = await db.war_rooms.find(
        {"members.user_id": current_user["id"]},
        {"_id": 0}
    ).to_list(50)
    return {"war_rooms": rooms}


@router.get("/war-rooms/{room_id}")
async def get_war_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific war room with member details"""
    room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this war room")
    
    # Get member details
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(100)
    room["members_details"] = members
    
    # Generate encryption key if room doesn't have one (for existing rooms)
    if not room.get("encryption_key"):
        encryption_key = secrets.token_urlsafe(32)
        await db.war_rooms.update_one(
            {"id": room_id},
            {"$set": {"encryption_key": encryption_key}}
        )
        room["encryption_key"] = encryption_key
    
    return room


async def broadcast_war_room_message(room_id: str, message: dict, exclude_user: str = None):
    """Broadcast message to war room members via WebSocket"""
    await ws_manager.broadcast_to_war_room(room_id, {
        "type": "war_room_message",
        "room_id": room_id,
        "message": message
    }, exclude_user)


@router.post("/war-rooms/{room_id}/messages")
async def post_war_room_message(room_id: str, message_data: dict, current_user: dict = Depends(get_current_user)):
    """Post a message to a war room"""
    room = await db.war_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    message = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "content": message_data.get("content"),
        "encrypted": message_data.get("encrypted", False),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.war_rooms.update_one({"id": room_id}, {"$push": {"messages": message}})
    
    # Broadcast to WebSocket subscribers
    asyncio.create_task(broadcast_war_room_message(room_id, message, current_user["id"]))
    
    return {"message": message}


@router.post("/war-rooms/{room_id}/join")
async def join_war_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """Join a war room"""
    room = await db.war_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if is_member:
        raise HTTPException(status_code=400, detail="Already a member")
    
    member = {
        "user_id": current_user["id"],
        "role": "member",
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.war_rooms.update_one(
        {"id": room_id},
        {"$push": {"members": member}}
    )
    
    return {"message": "Joined war room"}


@router.post("/war-rooms/{room_id}/leave")
async def leave_war_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """Leave a war room"""
    room = await db.war_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    is_lead = any(m["user_id"] == current_user["id"] and m["role"] == "lead" for m in room.get("members", []))
    if is_lead and len(room.get("members", [])) > 1:
        raise HTTPException(status_code=400, detail="Lead cannot leave while other members exist")
    
    await db.war_rooms.update_one(
        {"id": room_id},
        {"$pull": {"members": {"user_id": current_user["id"]}}}
    )
    
    return {"message": "Left war room"}


# ============== MILESTONES ROUTES ==============

@router.post("/milestones")
async def create_milestone(milestone: MilestoneCreate, current_user: dict = Depends(get_current_user)):
    """Create a milestone for a war room"""
    room = await db.war_rooms.find_one({"id": milestone.war_room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    milestone_id = str(uuid.uuid4())
    milestone_doc = {
        "id": milestone_id,
        "war_room_id": milestone.war_room_id,
        "title": milestone.title,
        "description": milestone.description,
        "assigned_to": milestone.assigned_to,
        "due_date": milestone.due_date,
        "status": "pending",
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.milestones.insert_one(milestone_doc)
    return {k: v for k, v in milestone_doc.items() if k != "_id"}


@router.get("/war-rooms/{room_id}/milestones")
async def get_room_milestones(room_id: str):
    """Get milestones for a war room"""
    milestones = await db.milestones.find({"war_room_id": room_id}, {"_id": 0}).to_list(100)
    return {"milestones": milestones}


@router.patch("/milestones/{milestone_id}")
async def update_milestone(milestone_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a milestone"""
    milestone = await db.milestones.find_one({"id": milestone_id})
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")
    
    update_dict = {k: v for k, v in update_data.items() if k in ["title", "description", "status", "assigned_to", "due_date"]}
    
    if update_dict.get("status") == "completed" and milestone.get("status") != "completed":
        update_dict["completed_at"] = datetime.now(timezone.utc).isoformat()
        if milestone.get("assigned_to"):
            await db.users.update_one({"id": milestone["assigned_to"]}, {"$inc": {"milestones_completed": 1}})
            await award_points(milestone["assigned_to"], "milestone_completed", 25)
    
    await db.milestones.update_one({"id": milestone_id}, {"$set": update_dict})
    return await db.milestones.find_one({"id": milestone_id}, {"_id": 0})
