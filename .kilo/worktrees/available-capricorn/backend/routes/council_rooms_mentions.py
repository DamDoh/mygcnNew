"""
Council Rooms @Mentions System
- Parse messages for @mentions
- Notify mentioned users via in-app notifications
- Real-time mention highlighting
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import List, Optional
import uuid
import re
import asyncio

from core.database import db
from core.realtime_manager import realtime_manager, EventType
from core.auth import get_current_user
from core.notifications import create_notification

router = APIRouter(tags=["Council Room Mentions"])


# Pattern to match @mentions: @username or @"Full Name"
MENTION_PATTERN = re.compile(r'@(\w+|\\"[^"]+\\")')


def extract_mentions(content: str) -> List[str]:
    """Extract mentioned names from message content"""
    mentions = []
    # Pattern for @name (single word) or @"Full Name" (quoted)
    matches = re.findall(r'@(?:"([^"]+)"|(\w+))', content)
    for match in matches:
        # match is a tuple (quoted_name, word_name)
        name = match[0] if match[0] else match[1]
        mentions.append(name.strip())
    return mentions


async def resolve_mentions_to_users(mentions: List[str], room_id: str) -> List[dict]:
    """Resolve mention names to actual user IDs from room members"""
    if not mentions:
        return []
    
    # Get room members
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        return []
    
    member_ids = [m["user_id"] for m in room.get("members", [])]
    
    # Get member details
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "id": 1, "full_name": 1}
    ).to_list(100)
    
    resolved = []
    for mention in mentions:
        mention_lower = mention.lower()
        for member in members:
            full_name = member.get("full_name", "")
            # Match by full name or first/last name part
            if (mention_lower == full_name.lower() or 
                mention_lower in full_name.lower().split() or
                full_name.lower().startswith(mention_lower)):
                resolved.append({
                    "user_id": member["id"],
                    "full_name": member["full_name"],
                    "mentioned_as": mention
                })
                break
    
    return resolved


async def process_message_mentions(
    room_id: str,
    room_title: str,
    message_id: str,
    message_content: str,
    sender_id: str,
    sender_name: str
):
    """Process @mentions in a message and send notifications"""
    # Extract mentions
    mentions = extract_mentions(message_content)
    if not mentions:
        return {"mentions": [], "notifications_sent": 0}
    
    # Resolve to users
    resolved_users = await resolve_mentions_to_users(mentions, room_id)
    
    # Send notifications (excluding sender)
    notifications_sent = 0
    for user in resolved_users:
        if user["user_id"] != sender_id:
            await create_notification(
                user_id=user["user_id"],
                notif_type="mention",
                title=f"{sender_name} mentioned you",
                message=f'In Council Room "{room_title}": "{message_content[:100]}..."' if len(message_content) > 100 else f'In Council Room "{room_title}": "{message_content}"',
                link=f"/council-rooms/{room_id}?highlight={message_id}"
            )
            notifications_sent += 1
    
    return {
        "mentions": [{"user_id": u["user_id"], "name": u["full_name"]} for u in resolved_users],
        "notifications_sent": notifications_sent
    }


@router.get("/council-rooms/{room_id}/mentionable-users")
async def get_mentionable_users(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get list of users that can be mentioned in this room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "id": 1, "full_name": 1, "sector": 1}
    ).to_list(100)
    
    # Add mention format hint
    mentionable = []
    for member in members:
        name = member.get("full_name", "Unknown")
        # Create mention formats
        first_name = name.split()[0] if name else "Unknown"
        mentionable.append({
            "user_id": member["id"],
            "full_name": name,
            "sector": member.get("sector", "B"),
            "mention_hints": [
                f"@{first_name}",
                f'@"{name}"'
            ]
        })
    
    return {"mentionable_users": mentionable}


@router.get("/council-rooms/{room_id}/mentions/my")
async def get_my_mentions(
    room_id: str,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get messages where current user was mentioned"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "messages": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Find messages mentioning current user
    user_name = current_user.get("full_name", "")
    first_name = user_name.split()[0].lower() if user_name else ""
    
    mentioned_messages = []
    for msg in room.get("messages", [])[::-1]:  # Reverse to get newest first
        content = msg.get("content", "").lower()
        if f"@{first_name}" in content or f'@"{user_name.lower()}"' in content or f"@{user_name.lower()}" in content:
            mentioned_messages.append(msg)
            if len(mentioned_messages) >= limit:
                break
    
    return {"mentions": mentioned_messages}


@router.post("/council-rooms/{room_id}/messages/with-mentions")
async def post_message_with_mentions(
    room_id: str,
    message_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Post a message and process any @mentions"""
    # Try new collection first
    room = await db.council_rooms.find_one({"id": room_id})
    collection = db.council_rooms
    
    if not room:
        room = await db.war_rooms.find_one({"id": room_id})
        collection = db.war_rooms
    
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    message_id = str(uuid.uuid4())
    content = message_data.get("content", "")
    
    # Extract and resolve mentions
    mentions = extract_mentions(content)
    resolved_mentions = await resolve_mentions_to_users(mentions, room_id)
    
    message = {
        "id": message_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "content": content,
        "message_type": message_data.get("message_type", "text"),
        "encrypted": message_data.get("encrypted", False),
        "mentions": [{"user_id": u["user_id"], "name": u["full_name"]} for u in resolved_mentions],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await collection.update_one({"id": room_id}, {"$push": {"messages": message}})
    
    # Broadcast new message to council room channel via WebSocket
    asyncio.create_task(
        realtime_manager.broadcast_to_council(
            room_id=room_id,
            event=EventType.COUNCIL_NEW_MESSAGE.value,
            data={
                "message": message,
                "room_id": room_id,
                "sender_id": current_user["id"],
                "sender_name": current_user["full_name"]
            },
            exclude_user=None
        )
    )
    
    # Process mention notifications
    mention_result = await process_message_mentions(
        room_id=room_id,
        room_title=room.get("title", "Council Room"),
        message_id=message_id,
        message_content=content,
        sender_id=current_user["id"],
        sender_name=current_user["full_name"]
    )
    
    return {
        "message": message,
        "mention_notifications": mention_result["notifications_sent"]
    }
