"""
VR Rooms Routes for GCN Backend
Real-time VR Consultation Chambers Management
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid
import asyncio

from core.database import db
from core.auth import get_current_user
from core.notifications import create_notification

router = APIRouter(tags=["VR Rooms"])

# Import ws_manager from server (will be set after app startup)
ws_manager = None

def set_ws_manager(manager):
    """Set the WebSocket manager reference"""
    global ws_manager
    ws_manager = manager

async def broadcast_vr_room_event(room_id: str, event_type: str, data: dict, exclude_user: str = None):
    """Broadcast VR room event to all subscribed users"""
    if ws_manager:
        message = {
            "type": "vr_room_event",
            "event": event_type,
            "room_id": room_id,
            "data": data
        }
        asyncio.create_task(ws_manager.broadcast_to_vr_room(room_id, message, exclude_user))

# Chamber type configurations (mirrors frontend)
CHAMBER_TYPES = {
    "council": {
        "name": "Council Chamber",
        "description": "Formal meetings for global leaders",
        "max_participants": 7
    },
    "innovation": {
        "name": "Innovation Lab",
        "description": "Brainstorming and creative sessions",
        "max_participants": 12
    },
    "meditation": {
        "name": "Meditation Space",
        "description": "Mindful discussions and reflection",
        "max_participants": 5
    }
}


@router.get("/vr-rooms/types")
async def get_chamber_types():
    """Get available VR chamber types and their configurations"""
    return {"chamber_types": CHAMBER_TYPES}


@router.post("/vr-rooms")
async def create_vr_room(room_data: dict, current_user: dict = Depends(get_current_user)):
    """
    Create a new VR consultation room.
    
    Request body:
    - chamber_type: 'council', 'innovation', or 'meditation'
    - title: Optional custom room title
    - description: Optional room description
    - is_private: Boolean (default: false)
    """
    chamber_type = room_data.get("chamber_type", "council")
    
    if chamber_type not in CHAMBER_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid chamber type. Must be one of: {list(CHAMBER_TYPES.keys())}")
    
    config = CHAMBER_TYPES[chamber_type]
    now = datetime.now(timezone.utc).isoformat()
    room_id = str(uuid.uuid4())
    
    # Create room document
    room_doc = {
        "id": room_id,
        "chamber_type": chamber_type,
        "title": room_data.get("title") or f"{config['name']} Session",
        "description": room_data.get("description") or config["description"],
        "max_participants": config["max_participants"],
        "is_private": room_data.get("is_private", False),
        "created_by": current_user["id"],
        "creator_name": current_user["full_name"],
        "status": "active",
        "participants": [{
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "sector": current_user.get("sector", "B"),
            "joined_at": now,
            "is_creator": True,
            "mic_enabled": True,
            "video_enabled": True
        }],
        "created_at": now,
        "ended_at": None
    }
    
    await db.vr_rooms.insert_one(room_doc)
    
    # Return without _id
    room_doc.pop("_id", None)
    
    return {
        "message": "VR room created",
        "room": room_doc
    }


@router.get("/vr-rooms")
async def list_vr_rooms(
    chamber_type: Optional[str] = None,
    status: str = "active",
    skip: int = 0,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """
    List VR rooms with optional filters.
    
    Query params:
    - chamber_type: Filter by chamber type
    - status: 'active' or 'ended' (default: active)
    - skip/limit: Pagination
    """
    query = {"status": status}
    
    if chamber_type:
        if chamber_type not in CHAMBER_TYPES:
            raise HTTPException(status_code=400, detail="Invalid chamber type")
        query["chamber_type"] = chamber_type
    
    # Don't show private rooms unless user is participant
    rooms_cursor = db.vr_rooms.find(
        {
            **query,
            "$or": [
                {"is_private": False},
                {"participants.user_id": current_user["id"]}
            ]
        },
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit)
    
    rooms = await rooms_cursor.to_list(limit)
    
    # Get counts by chamber type
    active_counts = {}
    for ctype in CHAMBER_TYPES.keys():
        count = await db.vr_rooms.count_documents({
            "chamber_type": ctype,
            "status": "active",
            "$or": [
                {"is_private": False},
                {"participants.user_id": current_user["id"]}
            ]
        })
        active_counts[ctype] = count
    
    total = await db.vr_rooms.count_documents(query)
    
    return {
        "rooms": rooms,
        "total": total,
        "active_counts": active_counts
    }


@router.get("/vr-rooms/{room_id}")
async def get_vr_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get details of a specific VR room"""
    room = await db.vr_rooms.find_one({"id": room_id}, {"_id": 0})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Check if private room and user not participant
    if room.get("is_private"):
        participant_ids = [p["user_id"] for p in room.get("participants", [])]
        if current_user["id"] not in participant_ids:
            raise HTTPException(status_code=403, detail="This is a private room")
    
    return {"room": room}


@router.post("/vr-rooms/{room_id}/join")
async def join_vr_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """
    Join an existing VR room.
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    if room["status"] != "active":
        raise HTTPException(status_code=400, detail="This room has ended")
    
    # Check if already in room
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if current_user["id"] in participant_ids:
        raise HTTPException(status_code=400, detail="You are already in this room")
    
    # Check max participants
    config = CHAMBER_TYPES.get(room["chamber_type"], {"max_participants": 7})
    if len(room["participants"]) >= config["max_participants"]:
        raise HTTPException(status_code=400, detail="Room is full")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Add participant
    new_participant = {
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "sector": current_user.get("sector", "B"),
        "joined_at": now,
        "is_creator": False,
        "mic_enabled": True,
        "video_enabled": True
    }
    
    await db.vr_rooms.update_one(
        {"id": room_id},
        {"$push": {"participants": new_participant}}
    )
    
    # Notify room creator
    if room["created_by"] != current_user["id"]:
        await create_notification(
            user_id=room["created_by"],
            notif_type="vr_room_join",
            title="New Participant",
            message=f"{current_user['full_name']} joined your VR chamber",
            link=f"/vr-chambers?room={room_id}",
            related_id=room_id
        )
    
    # Get updated room
    updated_room = await db.vr_rooms.find_one({"id": room_id}, {"_id": 0})
    
    # Broadcast participant joined event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="participant_joined",
        data={
            "participant": new_participant,
            "room": updated_room
        },
        exclude_user=current_user["id"]
    )
    
    return {
        "message": "Joined VR room",
        "room": updated_room
    }


@router.post("/vr-rooms/{room_id}/leave")
async def leave_vr_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """
    Leave a VR room.
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Check if in room
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if current_user["id"] not in participant_ids:
        raise HTTPException(status_code=400, detail="You are not in this room")
    
    # Remove participant
    await db.vr_rooms.update_one(
        {"id": room_id},
        {"$pull": {"participants": {"user_id": current_user["id"]}}}
    )
    
    # Get updated room
    updated_room = await db.vr_rooms.find_one({"id": room_id})
    
    # If no participants left, end the room
    if len(updated_room.get("participants", [])) == 0:
        await db.vr_rooms.update_one(
            {"id": room_id},
            {"$set": {
                "status": "ended",
                "ended_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        # Broadcast room ended event
        await broadcast_vr_room_event(
            room_id=room_id,
            event_type="room_ended",
            data={"reason": "no_participants"}
        )
        return {"message": "Left VR room. Room has ended (no participants remaining)."}
    
    # If creator left, transfer ownership to next participant
    if room["created_by"] == current_user["id"]:
        next_participant = updated_room["participants"][0]
        await db.vr_rooms.update_one(
            {"id": room_id},
            {
                "$set": {
                    "created_by": next_participant["user_id"],
                    "creator_name": next_participant["user_name"],
                    "participants.0.is_creator": True
                }
            }
        )
    
    # Get final updated room state
    final_room = await db.vr_rooms.find_one({"id": room_id}, {"_id": 0})
    
    # Broadcast participant left event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="participant_left",
        data={
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "room": final_room
        }
    )
    
    return {"message": "Left VR room"}


@router.delete("/vr-rooms/{room_id}")
async def close_vr_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """
    Close/end a VR room (creator only).
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    if room["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the room creator can close the room")
    
    if room["status"] == "ended":
        raise HTTPException(status_code=400, detail="Room is already ended")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.vr_rooms.update_one(
        {"id": room_id},
        {"$set": {
            "status": "ended",
            "ended_at": now
        }}
    )
    
    # Notify all participants
    for participant in room.get("participants", []):
        if participant["user_id"] != current_user["id"]:
            await create_notification(
                user_id=participant["user_id"],
                notif_type="vr_room_ended",
                title="Room Ended",
                message=f"The VR chamber '{room['title']}' has been closed by the host",
                link="/vr-chambers",
                related_id=room_id
            )
    
    # Broadcast room closed event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="room_closed",
        data={
            "closed_by": current_user["id"],
            "reason": "host_closed"
        }
    )
    
    return {"message": "VR room closed"}


@router.patch("/vr-rooms/{room_id}/participant")
async def update_participant_status(
    room_id: str,
    status_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Update participant status (mic/video).
    
    Request body:
    - mic_enabled: Boolean
    - video_enabled: Boolean
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Find participant
    participant_idx = None
    for i, p in enumerate(room.get("participants", [])):
        if p["user_id"] == current_user["id"]:
            participant_idx = i
            break
    
    if participant_idx is None:
        raise HTTPException(status_code=400, detail="You are not in this room")
    
    # Build update
    update_fields = {}
    if "mic_enabled" in status_data:
        update_fields[f"participants.{participant_idx}.mic_enabled"] = status_data["mic_enabled"]
    if "video_enabled" in status_data:
        update_fields[f"participants.{participant_idx}.video_enabled"] = status_data["video_enabled"]
    
    if update_fields:
        await db.vr_rooms.update_one(
            {"id": room_id},
            {"$set": update_fields}
        )
    
    # Return updated room
    updated_room = await db.vr_rooms.find_one({"id": room_id}, {"_id": 0})
    
    # Broadcast status update event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="participant_status_changed",
        data={
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "mic_enabled": status_data.get("mic_enabled"),
            "video_enabled": status_data.get("video_enabled"),
            "room": updated_room
        },
        exclude_user=current_user["id"]
    )
    
    return {"room": updated_room}


@router.get("/vr-rooms/stats/summary")
async def get_vr_stats(current_user: dict = Depends(get_current_user)):
    """Get VR rooms statistics"""
    # Active rooms count
    active_rooms = await db.vr_rooms.count_documents({"status": "active"})
    
    # Total rooms created
    total_rooms = await db.vr_rooms.count_documents({})
    
    # Active participants across all rooms
    active_rooms_data = await db.vr_rooms.find(
        {"status": "active"},
        {"participants": 1}
    ).to_list(None)
    
    total_participants = sum(len(room.get("participants", [])) for room in active_rooms_data)
    
    # Rooms by type
    type_counts = {}
    for ctype in CHAMBER_TYPES.keys():
        count = await db.vr_rooms.count_documents({
            "chamber_type": ctype,
            "status": "active"
        })
        type_counts[ctype] = count
    
    # User's active rooms
    user_rooms = await db.vr_rooms.count_documents({
        "status": "active",
        "participants.user_id": current_user["id"]
    })
    
    return {
        "active_rooms": active_rooms,
        "total_rooms": total_rooms,
        "total_participants": total_participants,
        "rooms_by_type": type_counts,
        "user_active_rooms": user_rooms
    }



# ============== VR ROOM CHAT ==============

@router.post("/vr-rooms/{room_id}/messages")
async def send_chat_message(
    room_id: str,
    message_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Send a chat message in a VR room.
    
    Request body:
    - content: Message text content
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    if room["status"] != "active":
        raise HTTPException(status_code=400, detail="Room has ended")
    
    # Check if user is participant
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if current_user["id"] not in participant_ids:
        raise HTTPException(status_code=403, detail="You must be in the room to send messages")
    
    content = message_data.get("content", "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message content is required")
    
    if len(content) > 1000:
        raise HTTPException(status_code=400, detail="Message too long (max 1000 characters)")
    
    now = datetime.now(timezone.utc).isoformat()
    message_id = str(uuid.uuid4())
    
    # Create message document
    message_doc = {
        "id": message_id,
        "room_id": room_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "sector": current_user.get("sector", "B"),
        "content": content,
        "created_at": now
    }
    
    await db.vr_room_messages.insert_one(message_doc)
    
    # Remove _id for response
    message_doc.pop("_id", None)
    
    # Broadcast message to all room participants
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="chat_message",
        data={
            "message": message_doc
        }
    )
    
    return {
        "message": "Message sent",
        "chat_message": message_doc
    }


@router.get("/vr-rooms/{room_id}/messages")
async def get_chat_messages(
    room_id: str,
    skip: int = 0,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """
    Get chat messages for a VR room.
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Check if user is/was participant or room is not private
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if room.get("is_private") and current_user["id"] not in participant_ids:
        raise HTTPException(status_code=403, detail="Cannot access messages from this private room")
    
    # Get messages sorted by time (oldest first for chat display)
    messages = await db.vr_room_messages.find(
        {"room_id": room_id},
        {"_id": 0}
    ).sort("created_at", 1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.vr_room_messages.count_documents({"room_id": room_id})
    
    return {
        "messages": messages,
        "total": total,
        "room_id": room_id
    }


@router.delete("/vr-rooms/{room_id}/messages/{message_id}")
async def delete_chat_message(
    room_id: str,
    message_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a chat message (only by message author or room creator).
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    message = await db.vr_room_messages.find_one({"id": message_id, "room_id": room_id})
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check permissions
    if message["user_id"] != current_user["id"] and room["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="You can only delete your own messages")
    
    await db.vr_room_messages.delete_one({"id": message_id})
    
    # Broadcast deletion
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="chat_message_deleted",
        data={
            "message_id": message_id,
            "deleted_by": current_user["id"]
        }
    )
    
    return {"message": "Message deleted"}



# ============== EMOJI REACTIONS ==============

# Allowed emoji reactions
ALLOWED_REACTIONS = ["👍", "❤️", "😂", "🎉", "🤔", "👏", "🔥", "💡"]


@router.post("/vr-rooms/{room_id}/messages/{message_id}/reactions")
async def add_reaction(
    room_id: str,
    message_id: str,
    reaction_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Add an emoji reaction to a chat message.
    
    Request body:
    - emoji: One of the allowed reaction emojis
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Check if user is participant
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if current_user["id"] not in participant_ids:
        raise HTTPException(status_code=403, detail="You must be in the room to react")
    
    message = await db.vr_room_messages.find_one({"id": message_id, "room_id": room_id})
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    emoji = reaction_data.get("emoji", "").strip()
    
    if emoji not in ALLOWED_REACTIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid emoji. Allowed reactions: {ALLOWED_REACTIONS}"
        )
    
    # Initialize reactions if not present
    reactions = message.get("reactions", {})
    
    # Each emoji maps to a list of user IDs who reacted
    if emoji not in reactions:
        reactions[emoji] = []
    
    # Check if user already reacted with this emoji
    if current_user["id"] in reactions[emoji]:
        raise HTTPException(status_code=400, detail="You already reacted with this emoji")
    
    # Add reaction
    reactions[emoji].append(current_user["id"])
    
    await db.vr_room_messages.update_one(
        {"id": message_id},
        {"$set": {"reactions": reactions}}
    )
    
    # Broadcast reaction event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="reaction_added",
        data={
            "message_id": message_id,
            "emoji": emoji,
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "reactions": reactions
        }
    )
    
    return {
        "message": "Reaction added",
        "emoji": emoji,
        "reactions": reactions
    }


@router.delete("/vr-rooms/{room_id}/messages/{message_id}/reactions/{emoji}")
async def remove_reaction(
    room_id: str,
    message_id: str,
    emoji: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Remove your emoji reaction from a chat message.
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    message = await db.vr_room_messages.find_one({"id": message_id, "room_id": room_id})
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # URL decode emoji if needed
    import urllib.parse
    emoji = urllib.parse.unquote(emoji)
    
    if emoji not in ALLOWED_REACTIONS:
        raise HTTPException(status_code=400, detail="Invalid emoji")
    
    reactions = message.get("reactions", {})
    
    if emoji not in reactions or current_user["id"] not in reactions[emoji]:
        raise HTTPException(status_code=400, detail="You haven't reacted with this emoji")
    
    # Remove user's reaction
    reactions[emoji].remove(current_user["id"])
    
    # Clean up empty emoji entries
    if not reactions[emoji]:
        del reactions[emoji]
    
    await db.vr_room_messages.update_one(
        {"id": message_id},
        {"$set": {"reactions": reactions}}
    )
    
    # Broadcast reaction removed event
    await broadcast_vr_room_event(
        room_id=room_id,
        event_type="reaction_removed",
        data={
            "message_id": message_id,
            "emoji": emoji,
            "user_id": current_user["id"],
            "reactions": reactions
        }
    )
    
    return {
        "message": "Reaction removed",
        "reactions": reactions
    }


@router.get("/vr-rooms/reactions/allowed")
async def get_allowed_reactions():
    """Get list of allowed emoji reactions."""
    return {"reactions": ALLOWED_REACTIONS}



# ============== READ RECEIPTS ==============

@router.post("/vr-rooms/{room_id}/messages/read")
async def mark_messages_read(
    room_id: str,
    read_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Mark messages as read by current user.
    
    Request body:
    - message_ids: List of message IDs to mark as read (optional, marks all if not provided)
    - up_to_timestamp: Mark all messages up to this timestamp as read (optional)
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    # Check if user is participant
    participant_ids = [p["user_id"] for p in room.get("participants", [])]
    if current_user["id"] not in participant_ids:
        raise HTTPException(status_code=403, detail="You must be in the room to mark messages as read")
    
    message_ids = read_data.get("message_ids", [])
    up_to_timestamp = read_data.get("up_to_timestamp")
    
    # Build query for messages to update
    query = {"room_id": room_id}
    
    if message_ids:
        query["id"] = {"$in": message_ids}
    elif up_to_timestamp:
        query["created_at"] = {"$lte": up_to_timestamp}
    else:
        # Mark all messages in room as read
        pass
    
    # Don't mark user's own messages
    query["user_id"] = {"$ne": current_user["id"]}
    
    # Get messages that need to be updated
    messages_to_update = await db.vr_room_messages.find(
        query,
        {"id": 1, "read_by": 1}
    ).to_list(None)
    
    updated_message_ids = []
    
    for msg in messages_to_update:
        read_by = msg.get("read_by", [])
        if current_user["id"] not in read_by:
            read_by.append(current_user["id"])
            await db.vr_room_messages.update_one(
                {"id": msg["id"]},
                {"$set": {"read_by": read_by}}
            )
            updated_message_ids.append(msg["id"])
    
    # Broadcast read receipt event if any messages were marked
    if updated_message_ids:
        await broadcast_vr_room_event(
            room_id=room_id,
            event_type="messages_read",
            data={
                "user_id": current_user["id"],
                "user_name": current_user["full_name"],
                "message_ids": updated_message_ids
            }
        )
    
    return {
        "message": f"Marked {len(updated_message_ids)} messages as read",
        "message_ids": updated_message_ids
    }


@router.get("/vr-rooms/{room_id}/messages/{message_id}/readers")
async def get_message_readers(
    room_id: str,
    message_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get list of users who have read a specific message.
    """
    room = await db.vr_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="VR room not found")
    
    message = await db.vr_room_messages.find_one(
        {"id": message_id, "room_id": room_id},
        {"_id": 0}
    )
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    read_by = message.get("read_by", [])
    
    # Get user details for readers
    readers = []
    for user_id in read_by:
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "full_name": 1})
        if user:
            readers.append({
                "user_id": user["id"],
                "user_name": user["full_name"]
            })
    
    return {
        "message_id": message_id,
        "read_by": readers,
        "read_count": len(readers)
    }
