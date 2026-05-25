"""
Direct Messaging Routes for GCN Backend
Handles private 1:1 messaging between users
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import asyncio
import json
import logging

from core.database import db
from core.auth import get_current_user
from core.notifications import create_notification
from core.realtime_manager import realtime_manager, EventType
from core.storage import put_object, get_object, delete_object, validate_image, get_public_url
from core.cache import cache_manager
from routes.push import send_push_notification_to_user
from models.schemas import MessageCreate, MessageResponse, MessageEdit, MessageForward, MessageReply, MessagePin, ConversationMute, ConversationArchive, DraftCreate, GroupInviteLink, GroupAvatarUpload, OnlineStatusUpdate, UserPresence, ConversationListItem, ConversationResponse, MessageRead, PushSubscription, ReactionCreate, ReactionResponse, GroupCreate, GroupResponse, GroupMember, GroupMemberAdd, GroupMemberUpdate, GroupUpdate, TypingIndicator

router = APIRouter(prefix="/messages", tags=["Messages"])
from core.enhanced_notification_triggers import enhanced_triggers

logger = logging.getLogger(__name__)

# Allowed media types for message attachments
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"]
ALLOWED_VIDEO_TYPES = ["video/mp4", "video/webm", "video/quicktime"]
ALLOWED_DOCUMENT_TYPES = ["application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
MAX_MEDIA_SIZE = 50 * 1024 * 1024  # 50MB max for message media


# ============== GROUP MANAGEMENT ==============

@router.post("/groups/create", response_model=GroupResponse)
async def create_group(
    group_data: GroupCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new group"""
    user_id = current_user["id"]
    
    # Create group document
    group_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    group_doc = {
        "id": group_id,
        "name": group_data.name,
        "description": group_data.description,
        "avatar_url": group_data.avatar_url,
        "created_by": user_id,
        "created_at": now,
        "updated_at": now,
        "is_active": True,
        "member_count": len(group_data.member_ids) + 1,  # +1 for creator
        "settings": {
            "allow_member_invites": True,
            "show_join_requests": False,
            "approval_required_for_join": False
        }
    }
    
    # Insert group into database
    await db.groups.insert_one(group_doc)
    
    # Add creator as admin member
    member_doc = {
        "id": str(uuid.uuid4()),
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "joined_at": now,
        "is_active": True,
        "left_at": None,
        "last_read_at": now
    }
    
    await db.group_members.insert_one(member_doc)
    
    # Add other members
    for member_id in group_data.member_ids:
        # Verify user exists
        user = await db.users.find_one({"id": member_id}, {"_id": 0})
        if user:
            member_doc = {
                "id": str(uuid.uuid4()),
                "group_id": group_id,
                "user_id": member_id,
                "role": "member",
                "joined_at": now,
                "is_active": True,
                "left_at": None,
                "last_read_at": now
            }
            await db.group_members.insert_one(member_doc)
    
    # Send real-time notification for group creation
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="group_created",
            channel=f"user:{user_id}",
            data={
                "group_id": group_id,
                "name": group_data.name,
                "created_at": now
            }
        )
    )
    
    return GroupResponse(**group_doc)


@router.get("/groups/{group_id}", response_model=GroupResponse)
async def get_group(
    group_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get group details"""
    user_id = current_user["id"]
    
    # Check if user is a member of the group
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this group")
    
    # Get group details
    group = await db.groups.find_one({"id": group_id, "is_active": True})
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Get member count
    member_count = await db.group_members.count_documents({
        "group_id": group_id,
        "is_active": True
    })
    
    group["member_count"] = member_count
    
    return GroupResponse(**group)


@router.put("/groups/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: str,
    group_data: GroupUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update group info"""
    user_id = current_user["id"]
    
    # Check if user is admin of the group
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=403, detail="Only group admins can update group info")
    
    # Get existing group
    group = await db.groups.find_one({"id": group_id, "is_active": True})
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Update group
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if group_data.name is not None:
        update_data["name"] = group_data.name
    if group_data.description is not None:
        update_data["description"] = group_data.description
    if group_data.avatar_url is not None:
        update_data["avatar_url"] = group_data.avatar_url
    if group_data.settings is not None:
        update_data["settings"] = group_data.settings
    
    await db.groups.update_one(
        {"id": group_id},
        {"$set": update_data}
    )
    
    # Get updated group
    updated_group = await db.groups.find_one({"id": group_id})
    updated_group["member_count"] = await db.group_members.count_documents({
        "group_id": group_id,
        "is_active": True
    })
    
    # Send real-time notification
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="group_updated",
            channel=f"user:{user_id}",
            data={
                "group_id": group_id,
                "updated_at": update_data["updated_at"]
            }
        )
    )
    
    return GroupResponse(**updated_group)


@router.delete("/groups/{group_id}")
async def delete_group(
    group_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete/deactivate group"""
    user_id = current_user["id"]
    
    # Check if user is admin of the group
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=403, detail="Only group admins can delete group")
    
    # Soft delete group
    await db.groups.update_one(
        {"id": group_id},
        {"$set": {
            "is_active": False,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Deactivate all members
    await db.group_members.update_many(
        {"group_id": group_id},
        {"$set": {
            "is_active": False,
            "left_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Send real-time notification
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="group_deleted",
            channel=f"user:{user_id}",
            data={
                "group_id": group_id
            }
        )
    )
    
    return {"message": "Group deleted successfully"}


@router.post("/groups/{group_id}/members", response_model=dict)
async def add_group_members(
    group_id: str,
    member_data: GroupMemberAdd,
    current_user: dict = Depends(get_current_user)
):
    """Add members to group"""
    user_id = current_user["id"]
    
    # Check if user is admin of the group
    admin_member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "is_active": True
    })
    
    if not admin_member:
        raise HTTPException(status_code=403, detail="Only group admins can add members")
    
    # Get group
    group = await db.groups.find_one({"id": group_id, "is_active": True})
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    now = datetime.now(timezone.utc).isoformat()
    added_count = 0
    
    for user_id_to_add in member_data.user_ids:
        # Skip if user is already a member
        existing_member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": user_id_to_add,
            "is_active": True
        })
        if existing_member:
            continue
        
        # Verify user exists
        user = await db.users.find_one({"id": user_id_to_add}, {"_id": 0})
        if not user:
            continue
        
        # Add member
        member_doc = {
            "id": str(uuid.uuid4()),
            "group_id": group_id,
            "user_id": user_id_to_add,
            "role": "member",
            "joined_at": now,
            "is_active": True,
            "left_at": None,
            "last_read_at": now
        }
        
        await db.group_members.insert_one(member_doc)
        added_count += 1
    
    # Update group member count
    if added_count > 0:
        await db.groups.update_one(
            {"id": group_id},
            {"$inc": {"member_count": added_count}}
        )
        
        # Send real-time notification
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=user_id,
                event="members_added",
                channel=f"user:{user_id}",
                data={
                    "group_id": group_id,
                    "added_count": added_count,
                    "added_at": now
                }
            )
        )
    
    return {"message": f"Added {added_count} members to group"}


@router.delete("/groups/{group_id}/members/{user_id}")
async def remove_group_member(
    group_id: str,
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove member from group"""
    requesting_user_id = current_user["id"]
    
    # Check if requesting user is admin
    admin_member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": requesting_user_id,
        "role": "admin",
        "is_active": True
    })
    
    if not admin_member:
        raise HTTPException(status_code=403, detail="Only group admins can remove members")
    
    # Cannot remove yourself (must transfer admin first or leave)
    if requesting_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot remove yourself from group. Leave the group instead or transfer admin rights.")
    
    # Get member to remove
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=404, detail="User is not a member of this group")
    
    # Remove member (soft delete)
    now = datetime.now(timezone.utc).isoformat()
    await db.group_members.update_one(
        {"group_id": group_id, "user_id": user_id},
        {"$set": {
            "is_active": False,
            "left_at": now
        }}
    )
    
    # Update group member count
    await db.groups.update_one(
        {"id": group_id},
        {"$inc": {"member_count": -1}}
    )
    
    # Send real-time notification
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=requesting_user_id,
            event="member_removed",
            channel=f"user:{requesting_user_id}",
            data={
                "group_id": group_id,
                "removed_user_id": user_id,
                "removed_at": now
            }
        )
    )
    
    # Also notify the removed user
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="removed_from_group",
            channel=f"user:{user_id}",
            data={
                "group_id": group_id,
                "removed_at": now
            }
        )
    )
    
    return {"message": "Member removed from group"}


@router.put("/groups/{group_id}/members/{user_id}/role", response_model=dict)
async def update_member_role(
    group_id: str,
    user_id: str,
    role_data: GroupMemberUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Change member role"""
    requesting_user_id = current_user["id"]
    new_role = role_data.role
    
    # Validate role
    if new_role not in ["admin", "moderator", "member"]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be admin, moderator, or member")
    
    # Check if requesting user is admin
    admin_member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": requesting_user_id,
        "role": "admin",
        "is_active": True
    })
    
    if not admin_member:
        raise HTTPException(status_code=403, detail="Only group admins can change member roles")
    
    # Cannot change own role (must transfer admin first)
    if requesting_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot change your own role. Transfer admin rights to another member first.")
    
    # Get member to update
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=404, detail="User is not a member of this group")
    
    # Update role
    now = datetime.now(timezone.utc).isoformat()
    await db.group_members.update_one(
        {"group_id": group_id, "user_id": user_id},
        {"$set": {
            "role": new_role,
            "updated_at": now
        }}
    )
    
    # Send real-time notification
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=requesting_user_id,
            event="member_role_changed",
            channel=f"user:{requesting_user_id}",
            data={
                "group_id": group_id,
                "user_id": user_id,
                "new_role": new_role,
                "changed_at": now
            }
        )
    )
    
    # Also notify the user whose role was changed
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="role_changed",
            channel=f"user:{user_id}",
            data={
                "group_id": group_id,
                "new_role": new_role,
                "changed_at": now
            }
        )
    )
    
    return {"message": f"Member role updated to {new_role}"}


@router.get("/groups/{group_id}/members")
async def get_group_members(
    group_id: str,
    current_user: dict = Depends(get_current_user),
    limit: int = 20,
    skip: int = 0
):
    """List group members"""
    user_id = current_user["id"]
    
    # Check if user is a member of the group
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this group")
    
    # Get group
    group = await db.groups.find_one({"id": group_id, "is_active": True})
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Get members with user details
    pipeline = [
        {"$match": {"group_id": group_id, "is_active": True}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$lookup": {
                "from": "users",
                "localField": "user_id",
                "foreignField": "id",
                "as": "user_info"
            }
        },
        {"$unwind": "$user_info"},
        {
            "$project": {
                "_id": 0,
                "id": "$user_info.id",
                "full_name": "$user_info.full_name",
                "avatar_url": "$user_info.avatar_url",
                "role": 1,
                "joined_at": 1,
                "is_active": 1
            }
        }
    ]
    
    members = await db.group_members.aggregate(pipeline).to_list(limit)
    
    # Get total count
    total_count = await db.group_members.count_documents({
        "group_id": group_id,
        "is_active": True
    })
    
    return {
        "members": members,
        "total_count": total_count,
        "limit": limit,
        "skip": skip
    }


@router.post("/upload-media")
async def upload_message_media(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload media (image/video/document) for a message"""
    # Validate file type
    allowed_types = ALLOWED_IMAGE_TYPES + ALLOWED_VIDEO_TYPES + ALLOWED_DOCUMENT_TYPES
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_MEDIA_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size is {MAX_MEDIA_SIZE // (1024*1024)}MB"
        )
    
    # Generate unique path
    ext = file.filename.split(".")[-1] if "." in file.filename else "bin"
    file_path = f"messages/{current_user['id']}/{uuid.uuid4()}.{ext}"
    
    try:
        result = put_object(file_path, content, file.content_type)
        public_url = get_public_url(file_path)
        
        return {
            "url": public_url,
            "storage_path": file_path,
            "content_type": file.content_type,
            "size": len(content)
        }
    except Exception as e:
        logger.error(f"Media upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload media: {str(e)}")


# ============== MESSAGE SENDING ==============

@router.post("/send", response_model=MessageResponse)
async def send_message(
    message_data: MessageCreate,
    current_user: dict = Depends(get_current_user)
):
    """Send a direct message or group message"""
    sender_id = current_user["id"]
    recipient_id = message_data.recipient_id
    group_id = message_data.group_id
    
    # Validate that either recipient_id or group_id is provided
    if not recipient_id and not group_id:
        raise HTTPException(status_code=400, detail="Either recipient_id or group_id must be provided")
    
    if recipient_id and group_id:
        raise HTTPException(status_code=400, detail="Cannot specify both recipient_id and group_id")
    
    # Handle group message
    if group_id:
        # Check if user is a member of the group
        member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": sender_id,
            "is_active": True
        })
        
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
        
        # Verify group exists and is active
        group = await db.groups.find_one({"id": group_id, "is_active": True})
        if not group:
            raise HTTPException(status_code=404, detail="Group not found or inactive")
        
        # Validate content
        content = message_data.content.strip()
        if not content:
            raise HTTPException(status_code=400, detail="Message content cannot be empty")
        
        if len(content) > 5000:
            raise HTTPException(status_code=400, detail="Message exceeds maximum length of 5000 characters")
        
        # Create message document
        message_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        message_doc = {
            "id": message_id,
            "sender_id": sender_id,
            "group_id": group_id,
            "content": content,
            "media_urls": message_data.media_urls or [],
            "created_at": now,
            "delivered_at": None,
            "read_at": None,
            "edited_at": None,
            "deleted_by_sender": False,
            "deleted_by_recipient": False,
            "reactions": [],
            "parent_message_id": message_data.parent_message_id if hasattr(message_data, 'parent_message_id') else None,
            "pinned": False,
            "delivery_status": "sent"
        }
        
        # Insert into messages collection
        await db.messages.insert_one(message_doc)
        
        # Send real-time WebSocket notification to group members
        # Get all active member IDs in the group
        members = await db.group_members.find(
            {"group_id": group_id, "is_active": True},
            {"user_id": 1}
        ).to_list(None)
        
        member_ids = [m["user_id"] for m in members]
        
        # Notify each member (except sender, who will get it via websocket connection)
        for user_id in member_ids:
            if user_id != sender_id:  # Don't notify sender twice
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=user_id,
                        event="group_message_sent",
                        channel=f"user:{user_id}",
                        data={
                            "message_id": message_id,
                            "group_id": group_id,
                            "sender_id": sender_id,
                            "sender_name": current_user["full_name"],
                            "sender_avatar": current_user.get("avatar_url"),
                            "content": content,
                            "created_at": now
                        }
                    )
                )
        
        # Return message (exclude internal fields)
        return MessageResponse(
            id=message_id,
            sender_id=sender_id,
            group_id=group_id,
            content=content,
            media_urls=message_data.media_urls or [],
            created_at=now,
            delivered_at=None,
            read_at=None,
            edited_at=None,
            deleted_by_sender=False,
            deleted_by_recipient=False,
            reactions=[],
            parent_message_id=message_data.parent_message_id if hasattr(message_data, 'parent_message_id') else None,
            pinned=False,
            delivery_status="sent"
        )
    
    # Handle direct message (existing logic)
    else:
        # Cannot message yourself
        if sender_id == recipient_id:
            raise HTTPException(status_code=400, detail="Cannot message yourself")
        
        # Verify recipient exists
        recipient = await db.users.find_one({"id": recipient_id}, {"_id": 0})
        if not recipient:
            raise HTTPException(status_code=404, detail="Recipient user not found")
        
        # Check if recipient has blocked sender
        blocked_users = await get_user_blocked_list(recipient_id)
        if sender_id in blocked_users:
            raise HTTPException(status_code=403, detail="You cannot message this user (they have blocked you)")
        
        # Validate content
        content = message_data.content.strip()
        if not content:
            raise HTTPException(status_code=400, detail="Message content cannot be empty")
        
        if len(content) > 5000:
            raise HTTPException(status_code=400, detail="Message exceeds maximum length of 5000 characters")
        
        # Create message document
        message_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        message_doc = {
            "id": message_id,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "content": content,
            "media_urls": message_data.media_urls or [],
            "created_at": now,
            "delivered_at": None,
            "read_at": None,
            "deleted_by_sender": False,
            "deleted_by_recipient": False
        }
        
        # Insert into messages collection
        await db.messages.insert_one(message_doc)
        
        # Create notification for recipient
        await create_notification(
            user_id=recipient_id,
            notif_type="new_message",
            title="New Message",
            message=f"{current_user['full_name']}: {content[:50]}...",
            link="/messages",
            related_id=message_id
        )
        
        # Send push notification for new message
        recipient_user = await db.users.find_one({"id": recipient_id}, {"_id": 0})
        if recipient_user:
            await send_push_notification_to_user(
                user_id=recipient_id,
                title="New Message",
                body=f"{current_user['full_name']}: {content[:50]}...",
                data={"type": "new_message", "messageId": message_id},
                tag="new_message"
            )
        
        # Send real-time WebSocket notification
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=recipient_id,
                event=EventType.MESSAGE_RECEIVED.value,
                channel=f"user:{recipient_id}",
                data={
                    "message_id": message_id,
                    "sender_id": sender_id,
                    "sender_name": current_user["full_name"],
                    "sender_avatar": current_user.get("avatar_url"),
                    "content": content,
                    "created_at": now
                }
            )
        )
        
        # Return message (exclude internal fields)
        return MessageResponse(
            id=message_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            content=content,
            media_urls=message_data.media_urls or [],
            created_at=now,
            delivered_at=None,
            read_at=None,
            deleted_by_sender=False,
            deleted_by_recipient=False
        )


# ============== GET CONVERSATIONS ==============

@router.get("/conversations", response_model=List[ConversationListItem])
async def get_conversations(
    current_user: dict = Depends(get_current_user),
    limit: int = 20,
    skip: int = 0
):
    """Get list of conversations (latest message per user or group)"""
    user_id = current_user["id"]
    
    # Get 1:1 conversations
    pipeline_1on1 = [
        {
            "$match": {
                "$or": [
                    {"sender_id": user_id, "deleted_by_sender": False},
                    {"recipient_id": user_id, "deleted_by_recipient": False}
                ],
                "group_id": {"$exists": False}  # Only 1:1 messages
            }
        },
        {
            "$sort": {"created_at": -1}
        },
        {
            "$group": {
                "_id": {
                    "$cond": [
                        {"$eq": ["$sender_id", user_id]},
                        "$recipient_id",
                        "$sender_id"
                    ]
                },
                "last_message": {"$first": "$content"},
                "last_message_at": {"$first": "$created_at"},
                "last_message_id": {"$first": "$id"}
            }
        },
        {"$sort": {"last_message_at": -1}},
        {"$skip": skip},
        {"$limit": limit}
    ]
    
    # Get group conversations
    pipeline_groups = [
        {
            "$match": {
                "$or": [
                    {"sender_id": user_id, "deleted_by_sender": False},
                    {"recipient_id": user_id, "deleted_by_recipient": False}
                ],
                "group_id": {"$exists": True, "$ne": None}  # Only group messages
            }
        },
        {
            "$sort": {"created_at": -1}
        },
        {
            "$group": {
                "_id": "$group_id",
                "last_message": {"$first": "$content"},
                "last_message_at": {"$first": "$created_at"},
                "last_message_id": {"$first": "$id"}
            }
        },
        {"$sort": {"last_message_at": -1}},
        {"$skip": skip},
        {"$limit": limit}
    ]
    
    # Execute both pipelines
    conversations_1on1 = await db.messages.aggregate(pipeline_1on1).to_list(limit)
    conversations_groups = await db.messages.aggregate(pipeline_groups).to_list(limit)
    
    # Combine and sort by last_message_at
    all_conversations = []
    
    # Process 1:1 conversations
    for conv in conversations_1on1:
        other_user_id = conv["_id"]
        user = await db.users.find_one(
            {"id": other_user_id},
            {"_id": 0, "password_hash": 0}
        )
        
        if user:
            # Count unread messages
            unread_count = await db.messages.count_documents({
                "sender_id": other_user_id,
                "recipient_id": user_id,
                "read_at": None,
                "deleted_by_recipient": False
            })
            
            all_conversations.append({
                "user_id": other_user_id,
                "full_name": user.get("full_name", "Unknown"),
                "avatar_url": user.get("avatar_url"),
                "last_message": conv["last_message"],
                "last_message_at": conv["last_message_at"],
                "unread_count": unread_count,
                "is_online": False,  # TODO: implement online status via Redis/WebSocket
                "is_group": False
            })
    
    # Process group conversations
    for conv in conversations_groups:
        group_id = conv["_id"]
        group = await db.groups.find_one(
            {"id": group_id, "is_active": True},
            {"_id": 0}
        )
        
        if group:
            # Count unread messages in group for this user
            # Get user's last read timestamp for this group
            member = await db.group_members.find_one({
                "group_id": group_id,
                "user_id": user_id,
                "is_active": True
            })
            last_read_at = member.get("last_read_at") if member else None
            
            # Count messages after last_read_at
            unread_query = {
                "group_id": group_id,
                "deleted_by_sender": False
            }
            if last_read_at:
                unread_query["created_at"] = {"$gt": last_read_at}
            
            unread_count = await db.messages.count_documents(unread_query)
            
            all_conversations.append({
                "user_id": None,  # Not applicable for groups
                "full_name": group.get("name", "Unknown Group"),
                "avatar_url": group.get("avatar_url"),
                "last_message": conv["last_message"],
                "last_message_at": conv["last_message_at"],
                "unread_count": unread_count,
                "is_online": False,  # Not applicable for groups
                "is_group": True,
                "group_name": group.get("name"),
                "group_avatar": group.get("avatar_url")
            })
    
    # Sort by last_message_at descending
    all_conversations.sort(key=lambda x: x["last_message_at"] or "", reverse=True)
    
    # Limit results
    all_conversations = all_conversations[:limit]
    
    # Convert to ConversationListItem objects
    result = []
    for conv in all_conversations:
        result.append(ConversationListItem(
            user_id=conv.get("user_id"),
            full_name=conv["full_name"],
            avatar_url=conv["avatar_url"],
            last_message=conv["last_message"],
            last_message_at=conv["last_message_at"],
            unread_count=conv["unread_count"],
            is_online=conv["is_online"],
            is_group=conv.get("is_group", False),
            group_name=conv.get("group_name"),
            group_avatar=conv.get("group_avatar")
        ))
    
    return result


# ============== GET CONVERSATION MESSAGES ==============

@router.get("/conversation/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
    limit: int = 50,
    before: Optional[str] = None  # Message ID for pagination
):
    """Get messages with a specific user or group (paginated)"""
    user_id = current_user["id"]
    
    # Validate conversation_id format
    if not conversation_id or len(conversation_id) != 36:  # UUID format
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    
    # Check if it's a user ID (1:1 conversation) or group ID
    # First check if it's a valid user
    other_user = await db.users.find_one({"id": conversation_id}, {"_id": 0})
    is_user_conversation = other_user is not None
    
    # Check if it's a valid group
    group = await db.groups.find_one({"id": conversation_id, "is_active": True})
    is_group_conversation = group is not None
    
    if not is_user_conversation and not is_group_conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Handle 1:1 conversation
    if is_user_conversation and not is_group_conversation:
        # Verify other user exists
        if not other_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Build query
        query = {
            "$or": [
                {"sender_id": user_id, "recipient_id": conversation_id, "deleted_by_sender": False},
                {"sender_id": conversation_id, "recipient_id": user_id, "deleted_by_recipient": False}
            ],
            "group_id": {"$exists": False}  # Only 1:1 messages
        }
        
        # Add pagination: get messages before a certain timestamp/ID
        if before:
            message = await db.messages.find_one({"id": before})
            if message:
                query["created_at"] = {"$lt": message["created_at"]}
        
        # Fetch messages sorted by creation time (oldest first for chat)
        messages = await db.messages.find(
            query,
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Reverse to get chronological order (oldest first)
        messages.reverse()
        
        # Mark messages as delivered (if recipient is current user)
        message_ids = [m["id"] for m in messages if m["recipient_id"] == user_id and not m.get("delivered_at")]
        if message_ids:
            await db.messages.update_many(
                {"id": {"$in": message_ids}},
                {"$set": {"delivered_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Convert to response models
        message_responses = [
            MessageResponse(
                id=m["id"],
                sender_id=m["sender_id"],
                recipient_id=m["recipient_id"],
                content=m["content"],
                media_urls=m.get("media_urls", []),
                created_at=m["created_at"],
                delivered_at=m.get("delivered_at"),
                read_at=m.get("read_at"),
                edited_at=m.get("edited_at"),
                deleted_by_sender=m.get("deleted_by_sender", False),
                deleted_by_recipient=m.get("deleted_by_recipient", False),
                reactions=m.get("reactions", []),
                parent_message_id=m.get("parent_message_id"),
                pinned=m.get("pinned", False),
                delivery_status=m.get("delivery_status", "sent"),
                reply_count=m.get("reply_count", 0)
            )
            for m in messages
        ]
        
        # Get total count for pagination
        total_count = await db.messages.count_documents(query)
        has_more = total_count > limit if before else total_count > limit
        
        return ConversationResponse(
            user_id=conversation_id,
            group_id=None,
            full_name=other_user.get("full_name", "Unknown"),
            avatar_url=other_user.get("avatar_url"),
            messages=message_responses,
            has_more=has_more,
            total_count=total_count
        )
    
    # Handle group conversation
    elif is_group_conversation:
        # Check if user is a member of the group
        member = await db.group_members.find_one({
            "group_id": conversation_id,
            "user_id": user_id,
            "is_active": True
        })
        
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
        
        # Build query for group messages
        query = {
            "group_id": conversation_id,
            "deleted_by_sender": False
        }
        
        # Add pagination: get messages before a certain timestamp/ID
        if before:
            message = await db.messages.find_one({"id": before})
            if message:
                query["created_at"] = {"$lt": message["created_at"]}
        
        # Fetch messages sorted by creation time (oldest first for chat)
        messages = await db.messages.find(
            query,
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Reverse to get chronological order (oldest first)
        messages.reverse()
        
        # Mark messages as delivered (if recipient is current user)
        # For groups, we consider a message delivered when it's received by the user
        # We'll handle read receipts separately
        message_ids = [m["id"] for m in messages if not m.get("delivered_at")]
        if message_ids:
            await db.messages.update_many(
                {"id": {"$in": message_ids}},
                {"$set": {"delivered_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Convert to response models
        message_responses = [
            MessageResponse(
                id=m["id"],
                sender_id=m["sender_id"],
                recipient_id=m.get("recipient_id"),
                group_id=m.get("group_id"),
                content=m["content"],
                media_urls=m.get("media_urls", []),
                created_at=m["created_at"],
                delivered_at=m.get("delivered_at"),
                read_at=m.get("read_at"),
                edited_at=m.get("edited_at"),
                deleted_by_sender=m.get("deleted_by_sender", False),
                deleted_by_recipient=m.get("deleted_by_recipient", False),
                reactions=m.get("reactions", []),
                parent_message_id=m.get("parent_message_id"),
                pinned=m.get("pinned", False),
                delivery_status=m.get("delivery_status", "sent"),
                reply_count=m.get("reply_count", 0)
            )
            for m in messages
        ]
        
        # Get total count for pagination
        total_count = await db.messages.count_documents(query)
        has_more = total_count > limit if before else total_count > limit
        
        return ConversationResponse(
            user_id=None,
            group_id=conversation_id,
            full_name=group.get("name", "Unknown Group"),
            avatar_url=group.get("avatar_url"),
            messages=message_responses,
            has_more=has_more,
            total_count=total_count
        )


# ============== MARK MESSAGES AS READ ==============

@router.put("/read")
async def mark_messages_read(
    read_data: MessageRead,
    current_user: dict = Depends(get_current_user)
):
    """Mark messages as read"""
    user_id = current_user["id"]
    update_data = {"$set": {"read_at": datetime.now(timezone.utc).isoformat()}}
    
    if read_data.message_ids:
        # Mark specific messages as read
        result = await db.messages.update_many(
            {
                "id": {"$in": read_data.message_ids},
                "recipient_id": user_id,
                "read_at": None
            },
            update_data
        )
        marked_count = result.modified_count
    elif read_data.up_to_timestamp:
        # Mark all messages up to timestamp as read
        result = await db.messages.update_many(
            {
                "recipient_id": user_id,
                "read_at": None,
                "created_at": {"$lte": read_data.up_to_timestamp}
            },
            update_data
        )
        marked_count = result.modified_count
    else:
        # Mark all messages as read
        result = await db.messages.update_many(
            {
                "recipient_id": user_id,
                "read_at": None
            },
            update_data
        )
        marked_count = result.modified_count
    
    # Update last_read_at for group members if applicable
    if read_data.message_ids:
        # Get the first message to check if it's a group message
        first_message = await db.messages.find_one({"id": read_data.message_ids[0]})
        if first_message and first_message.get("group_id"):
            group_id = first_message["group_id"]
            # Update last_read_at for this user in this group
            await db.group_members.update_one(
                {"group_id": group_id, "user_id": user_id},
                {"$set": {"last_read_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Send real-time notification for read receipt
            asyncio.create_task(
                realtime_manager.send_to_user(
                    user_id=user_id,
                    event="message_read",
                    channel=f"group:{group_id}",
                    data={
                        "message_ids": read_data.message_ids,
                        "read_at": datetime.now(timezone.utc).isoformat(),
                        "user_id": user_id
                    }
                )
            )
    
    return {
        "message": f"Marked {marked_count} messages as read",
        "marked_count": marked_count
    }


# ============== MESSAGE REACTIONS ==============

@router.post("/messages/{message_id}/reactions", response_model=ReactionResponse)
async def add_reaction(
    message_id: str,
    reaction_data: ReactionCreate,
    current_user: dict = Depends(get_current_user)
):
    """Add a reaction to a message"""
    user_id = current_user["id"]
    
    # Verify message exists and user has access
    message = await db.messages.find_one({"id": message_id})
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check if user is sender or recipient (for 1:1) or group member (for group)
    has_access = False
    if message.get("group_id"):
        # Group message - check if user is group member
        member = await db.group_members.find_one({
            "group_id": message["group_id"],
            "user_id": user_id,
            "is_active": True
        })
        has_access = member is not None
    else:
        # 1:1 message - check if user is sender or recipient
        has_access = (user_id == message.get("sender_id") or 
                     user_id == message.get("recipient_id"))
    
    if not has_access:
        raise HTTPException(status_code=403, detail="No access to this message")
    
    # Check if user already reacted with this reaction
    existing_reaction = None
    for reaction in message.get("reactions", []):
        if reaction.get("user_id") == user_id and reaction.get("reaction") == reaction_data.reaction:
            existing_reaction = reaction
            break
    
    if existing_reaction:
        # Remove reaction (toggle off)
        await db.messages.update_one(
            {"id": message_id},
            {"$pull": {"reactions": {"user_id": user_id, "reaction": reaction_data.reaction}}}
        )
        
        # Send real-time notification for reaction removed
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=user_id,
                event="reaction_removed",
                channel=f"message:{message_id}",
                data={
                    "message_id": message_id,
                    "user_id": user_id,
                    "reaction": reaction_data.reaction,
                    "removed_at": datetime.now(timezone.utc).isoformat()
                }
            )
        )
        
        # Return updated message without this reaction
        updated_message = await db.messages.find_one({"id": message_id})
        return ReactionResponse(
            id=str(uuid.uuid4()),
            message_id=message_id,
            user_id=user_id,
            reaction=reaction_data.reaction,
            created_at=datetime.now(timezone.utc).isoformat()
        )
    else:
        # Add reaction
        reaction_doc = {
            "id": str(uuid.uuid4()),
            "message_id": message_id,
            "user_id": user_id,
            "reaction": reaction_data.reaction,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Add reaction to message
        await db.messages.update_one(
            {"id": message_id},
            {"$push": {"reactions": {
                "user_id": user_id,
                "reaction": reaction_data.reaction,
                "created_at": reaction_doc["created_at"]
            }}}
        )
        
        # Send real-time notification for reaction added
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=user_id,
                event="reaction_added",
                channel=f"message:{message_id}",
                data={
                    "message_id": message_id,
                    "user_id": user_id,
                    "reaction": reaction_data.reaction,
                    "created_at": reaction_doc["created_at"]
                }
            )
        )

        # Send push notification for reaction (to message sender)
        if user_id != message.get("sender_id"):
            asyncio.create_task(
                enhanced_triggers.notify_message_reaction(
                    message_id=message_id,
                    reactor_user_id=user_id,
                    reactor_name=current_user.get("full_name", "Someone"),
                    reaction=reaction_data.reaction,
                    message_sender_id=message.get("sender_id"),
                    message_content=message.get("content", ""),
                    conversation_id=message.get("group_id") or message.get("recipient_id")
                )
            )

        return ReactionResponse(**reaction_doc)


@router.delete("/messages/{message_id}/reactions/{reaction}")
async def remove_reaction(
    message_id: str,
    reaction: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a reaction from a message"""
    user_id = current_user["id"]
    
    # Verify message exists and user has access
    message = await db.messages.find_one({"id": message_id})
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check if user is sender or recipient (for 1:1) or group member (for group)
    has_access = False
    if message.get("group_id"):
        # Group message - check if user is group member
        member = await db.group_members.find_one({
            "group_id": message["group_id"],
            "user_id": user_id,
            "is_active": True
        })
        has_access = member is not None
    else:
        # 1:1 message - check if user is sender or recipient
        has_access = (user_id == message.get("sender_id") or 
                     user_id == message.get("recipient_id"))
    
    if not has_access:
        raise HTTPException(status_code=403, detail="No access to this message")
    
    # Remove reaction
    result = await db.messages.update_one(
        {"id": message_id},
        {"$pull": {"reactions": {"user_id": user_id, "reaction": reaction}}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Reaction not found")
    
    # Send real-time notification for reaction removed
    asyncio.create_task(
        realtime_manager.send_to_user(
            user_id=user_id,
            event="reaction_removed",
            channel=f"message:{message_id}",
            data={
                "message_id": message_id,
                "user_id": user_id,
                "reaction": reaction,
                "removed_at": datetime.now(timezone.utc).isoformat()
            }
        )
    )
    
    return {"message": "Reaction removed"}


# ============== TYPING INDICATORS ==============

@router.post("/typing/{conversation_id}")
async def set_typing(
    conversation_id: str,
    typing_data: TypingIndicator,
    current_user: dict = Depends(get_current_user)
):
    """Set typing indicator for a conversation"""
    user_id = current_user["id"]
    is_typing = typing_data.is_typing
    
    # Validate conversation_id
    if not conversation_id or len(conversation_id) != 36:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    
    # Check if it's a user ID (1:1 conversation) or group ID
    other_user = await db.users.find_one({"id": conversation_id}, {"_id": 0})
    is_user_conversation = other_user is not None
    
    group = await db.groups.find_one({"id": conversation_id, "is_active": True})
    is_group_conversation = group is not None
    
    if not is_user_conversation and not is_group_conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Handle 1:1 conversation typing
    if is_user_conversation and not is_group_conversation:
        # For 1:1, we'll use a simpler approach - just notify the other user
        # In a production app, we might store this in Redis with TTL
        if is_typing:
            # Send typing start notification
            asyncio.create_task(
                realtime_manager.send_to_user(
                    user_id=other_user["id"],
                    event="typing_start",
                    channel=f"user:{other_user['id']}",
                    data={
                        "conversation_id": conversation_id,
                        "user_id": user_id,
                        "user_name": current_user["full_name"],
                        "typing": True
                    }
                )
            )
        else:
            # Send typing stop notification
            asyncio.create_task(
                realtime_manager.send_to_user(
                    user_id=other_user["id"],
                    event="typing_stop",
                    channel=f"user:{other_user['id']}",
                    data={
                        "conversation_id": conversation_id,
                        "user_id": user_id,
                        "user_name": current_user["full_name"],
                        "typing": False
                    }
                )
            )
    
    # Handle group conversation typing
    elif is_group_conversation:
        # Check if user is a member of the group
        member = await db.group_members.find_one({
            "group_id": conversation_id,
            "user_id": user_id,
            "is_active": True
        })
        
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
        
        if is_typing:
            # Set typing indicator (with TTL-like behavior using timestamp)
            typing_doc = {
                "id": str(uuid.uuid4()),
                "group_id": conversation_id,
                "user_id": user_id,
                "is_typing": True,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Upsert typing indicator
            await db.typing_indicators.update_one(
                {"group_id": conversation_id, "user_id": user_id},
                {"$set": typing_doc},
                upsert=True
            )
            
            # Send typing start notification to group members
            members = await db.group_members.find(
                {"group_id": conversation_id, "is_active": True},
                {"user_id": 1}
            ).to_list(None)
            
            member_ids = [m["user_id"] for m in members if m["user_id"] != user_id]
            
            for member_id in member_ids:
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=member_id,
                        event="typing_start",
                        channel=f"group:{conversation_id}",
                        data={
                            "group_id": conversation_id,
                            "user_id": user_id,
                            "user_name": current_user["full_name"],
                            "typing": True
                        }
                    )
                )
        else:
            # Clear typing indicator
            await db.typing_indicators.delete_one(
                {"group_id": conversation_id, "user_id": user_id}
            )
            
            # Send typing stop notification to group members
            members = await db.group_members.find(
                {"group_id": conversation_id, "is_active": True},
                {"user_id": 1}
            ).to_list(None)
            
            member_ids = [m["user_id"] for m in members if m["user_id"] != user_id]
            
            for member_id in member_ids:
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=member_id,
                        event="typing_stop",
                        channel=f"group:{conversation_id}",
                        data={
                            "group_id": conversation_id,
                            "user_id": user_id,
                            "user_name": current_user["full_name"],
                            "typing": False
                        }
                    )
                )
    
    return {"message": "Typing indicator updated"}


# ============== GET UNREAD COUNT ==============


# ============== DELETE/UNSEND MESSAGE ==============

@router.delete("/{message_id}")
async def delete_message(
    message_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a message (soft delete - only sender or recipient can delete their own copy)"""
    user_id = current_user["id"]
    
    # Find the message
    message = await db.messages.find_one({"id": message_id})
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check authorization: only sender or recipient can delete
    if user_id not in [message.get("sender_id"), message.get("recipient_id")]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this message")
    
    # Soft delete: mark as deleted for the requesting user only
    field_to_set = "deleted_by_sender" if user_id == message["sender_id"] else "deleted_by_recipient"
    
    await db.messages.update_one(
        {"id": message_id},
        {"$set": {field_to_set: True}}
    )
    
    return {"message": "Message deleted"}


# ============== GET UNREAD COUNT ==============

@router.get("/unread/count")
async def get_unread_count(current_user: dict = Depends(get_current_user)):
    """Get total unread message count"""
    user_id = current_user["id"]
    
    # Count unread 1:1 messages
    unread_1on1 = await db.messages.count_documents({
        "recipient_id": user_id,
        "read_at": None,
        "deleted_by_recipient": False
    })
    
    # Count unread group messages
    # Get all groups the user is a member of
    user_groups = await db.group_members.find(
        {"user_id": user_id, "is_active": True},
        {"group_id": 1}
    ).to_list(None)
    
    group_ids = [g["group_id"] for g in user_groups]
    
    unread_group = 0
    for group_id in group_ids:
        # Get user's last read timestamp for this group
        member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": user_id,
            "is_active": True
        })
        last_read_at = member.get("last_read_at") if member else None
        
        # Count messages after last_read_at
        unread_query = {
            "group_id": group_id,
            "deleted_by_sender": False
        }
        if last_read_at:
            unread_query["created_at"] = {"$gt": last_read_at}
        
        unread_group += await db.messages.count_documents(unread_query)
    
    total_unread = unread_1on1 + unread_group
    
    return {"unread_count": total_unread}


# ============== BLOCK USER FROM MESSAGING ==============

async def get_user_blocked_list(user_id: str) -> List[str]:
    """Helper: get list of users blocked by this user"""
    settings = await db.privacy_settings.find_one({"user_id": user_id})
    if settings:
        return settings.get("blocked_users", [])
    return []


# ============== PUSH NOTIFICATION SUBSCRIPTION ==============

@router.post("/push/subscribe")
async def subscribe_push_notifications(
    subscription: PushSubscription,
    current_user: dict = Depends(get_current_user)
):
    """Save push notification subscription (WebPush)"""
    user_id = current_user["id"]
    
    # Store subscription in database
    await db.push_subscriptions.update_one(
        {"user_id": user_id, "endpoint": subscription.endpoint},
        {
            "$set": {
                "user_id": user_id,
                "endpoint": subscription.endpoint,
                "keys": subscription.keys,
                "device_id": subscription.device_id,
                "device_name": subscription.device_name,
                "platform": subscription.platform,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    return {"message": "Push subscription saved"}


@router.delete("/push/unsubscribe")
async def unsubscribe_push_notifications(
    endpoint: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove push notification subscription"""
    user_id = current_user["id"]
    
    await db.push_subscriptions.delete_one({
        "user_id": user_id,
        "endpoint": endpoint
    })
    
    return {"message": "Push subscription removed"}


# ============== MESSAGE SEARCH ==============

@router.get("/search")
async def search_messages(
    query: str,
    current_user: dict = Depends(get_current_user),
    limit: int = 20,
    group_id: Optional[str] = None  # Optional group ID to search within a specific group
):
    """Search through own messages"""
    user_id = current_user["id"]
    
    if not query or len(query.strip()) < 2:
        raise HTTPException(status_code=400, detail="Search query must be at least 2 characters")
    
    # Case-insensitive search in content
    regex_pattern = {"$regex": query, "$options": "i"}
    
    # Build base query
    base_query = {
        "$or": [
            {"sender_id": user_id, "content": regex_pattern, "deleted_by_sender": False},
            {"recipient_id": user_id, "content": regex_pattern, "deleted_by_recipient": False}
        ]
    }
    
    # If group_id is provided, search within that group
    if group_id:
        # Verify user is member of the group
        member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": user_id,
            "is_active": True
        })
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
        
        # Modify query to search in group
        base_query = {
            "$or": [
                {"sender_id": user_id, "content": regex_pattern, "group_id": group_id, "deleted_by_sender": False},
                {"recipient_id": user_id, "content": regex_pattern, "group_id": group_id, "deleted_by_recipient": False}
            ]
        }
    
    results = await db.messages.find(
        base_query,
        {"_id": 0, "content": 1, "sender_id": 1, "recipient_id": 1, "group_id": 1, "created_at": 1}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    # Enrich with user or group names
    enriched = []
    for msg in results:
        if msg.get("group_id"):
            # Group message
            group = await db.groups.find_one({"id": msg["group_id"]}, {"_id": 0, "name": 1, "avatar_url": 1})
            enriched.append({
                "message": msg,
                "group": group
            })
        else:
            # 1:1 message
            other_id = msg["recipient_id"] if msg["sender_id"] == user_id else msg["sender_id"]
            user = await db.users.find_one({"id": other_id}, {"_id": 0, "full_name": 1, "avatar_url": 1})
            enriched.append({
                "message": msg,
                "other_user": user
            })
    
    return {"results": enriched, "query": query, "group_id": group_id}


# ============== ENHANCED MESSAGE FEATURES ==============

@router.put("/{message_id}/edit", response_model=MessageResponse)
async def edit_message(
    message_id: str,
    edit_data: MessageEdit,
    current_user: dict = Depends(get_current_user)
):
    """Edit a message (soft edit with edited_at timestamp)"""
    user_id = current_user["id"]
    
    # Find the message
    message = await db.messages.find_one({"id": message_id})
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check authorization: only sender can edit
    if user_id != message.get("sender_id"):
        raise HTTPException(status_code=403, detail="Only the sender can edit this message")
    
    # Cannot edit if message has been deleted by sender
    if message.get("deleted_by_sender"):
        raise HTTPException(status_code=400, detail="Cannot edit a deleted message")
    
    # Validate content
    content = edit_data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message content cannot be empty")
    
    if len(content) > 5000:
        raise HTTPException(status_code=400, detail="Message exceeds maximum length of 5000 characters")
    
    # Update message
    now = datetime.now(timezone.utc).isoformat()
    update_data = {
        "content": content,
        "edited_at": now
    }
    if edit_data.media_urls is not None:
        update_data["media_urls"] = edit_data.media_urls
    
    await db.messages.update_one(
        {"id": message_id},
        {"$set": update_data}
    )
    
    # Get updated message
    updated_message = await db.messages.find_one({"id": message_id})
    
    # Send real-time notification
    conversation_id = message.get("group_id") or message.get("recipient_id")
    if message.get("group_id"):
        asyncio.create_task(
            realtime_manager.broadcast_to_channel(
                channel=f"group:{message['group_id']}",
                event="message_edited",
                data={
                    "message_id": message_id,
                    "group_id": message["group_id"],
                    "sender_id": user_id,
                    "content": content,
                    "edited_at": now
                }
            )
        )
    else:
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=message.get("recipient_id"),
                event="message_edited",
                channel=f"user:{message['recipient_id']}",
                data={
                    "message_id": message_id,
                    "sender_id": user_id,
                    "content": content,
                    "edited_at": now
                }
            )
        )
    
    return MessageResponse(
        id=message_id,
        sender_id=updated_message["sender_id"],
        recipient_id=updated_message.get("recipient_id"),
        group_id=updated_message.get("group_id"),
        content=content,
        media_urls=updated_message.get("media_urls", []),
        created_at=updated_message["created_at"],
        delivered_at=updated_message.get("delivered_at"),
        read_at=updated_message.get("read_at"),
        edited_at=now,
        deleted_by_sender=updated_message.get("deleted_by_sender", False),
        deleted_by_recipient=updated_message.get("deleted_by_recipient", False),
        reactions=updated_message.get("reactions", []),
        parent_message_id=updated_message.get("parent_message_id"),
        pinned=updated_message.get("pinned", False),
        delivery_status="sent"
    )


@router.post("/{message_id}/forward", response_model=dict)
async def forward_message(
    message_id: str,
    forward_data: MessageForward,
    current_user: dict = Depends(get_current_user)
):
    """Forward a message to another conversation"""
    user_id = current_user["id"]
    
    # Get the original message
    original_message = await db.messages.find_one({"id": message_id})
    if not original_message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check authorization: user must be sender or recipient
    has_access = (user_id == original_message.get("sender_id") or 
                  user_id == original_message.get("recipient_id"))
    if not has_access:
        raise HTTPException(status_code=403, detail="No access to forward this message")
    
    # Determine if forwarding to user or group
    conversation_id = forward_data.conversation_id
    
    # Check if it's a user or group
    recipient_user = await db.users.find_one({"id": conversation_id}, {"_id": 0})
    group = await db.groups.find_one({"id": conversation_id, "is_active": True})
    
    if not recipient_user and not group:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # If it's a group, check membership
    if group:
        member = await db.group_members.find_one({
            "group_id": conversation_id,
            "user_id": user_id,
            "is_active": True
        })
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
    
    # Create forwarded message
    new_message_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    new_message = {
        "id": new_message_id,
        "sender_id": user_id,
        "recipient_id": conversation_id if recipient_user else None,
        "group_id": conversation_id if group else None,
        "content": forward_data.forward_note or original_message["content"],
        "media_urls": original_message.get("media_urls", []),
        "created_at": now,
        "delivered_at": None,
        "read_at": None,
        "edited_at": None,
        "deleted_by_sender": False,
        "deleted_by_recipient": False,
        "reactions": [],
        "forwarded_from": message_id,  # Track original message
        "is_forward": True
    }
    
    await db.messages.insert_one(new_message)
    
    # Send notification
    if recipient_user:
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=conversation_id,
                event=EventType.MESSAGE_RECEIVED.value,
                channel=f"user:{conversation_id}",
                data={
                    "message_id": new_message_id,
                    "sender_id": user_id,
                    "sender_name": current_user["full_name"],
                    "sender_avatar": current_user.get("avatar_url"),
                    "content": new_message["content"],
                    "created_at": now,
                    "is_forward": True
                }
            )
        )
    else:  # group
        members = await db.group_members.find(
            {"group_id": conversation_id, "is_active": True},
            {"user_id": 1}
        ).to_list(None)
        
        for member in members:
            if member["user_id"] != user_id:
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=member["user_id"],
                        event="group_message_sent",
                        channel=f"user:{member['user_id']}",
                        data={
                            "message_id": new_message_id,
                            "group_id": conversation_id,
                            "sender_id": user_id,
                            "sender_name": current_user["full_name"],
                            "sender_avatar": current_user.get("avatar_url"),
                            "content": new_message["content"],
                            "created_at": now,
                            "is_forward": True
                        }
                    )
                )
    
    return {
        "message": "Message forwarded successfully",
        "new_message_id": new_message_id,
        "conversation_id": conversation_id
    }


@router.post("/reply", response_model=MessageResponse)
async def reply_to_message(
    reply_data: MessageReply,
    current_user: dict = Depends(get_current_user)
):
    """Reply to a message (creates a threaded response)"""
    user_id = current_user["id"]
    
    # Get parent message
    parent_message = await db.messages.find_one({"id": reply_data.parent_message_id})
    if not parent_message:
        raise HTTPException(status_code=404, detail="Parent message not found")
    
    # Determine conversation (same as parent)
    group_id = parent_message.get("group_id")
    recipient_id = parent_message.get("recipient_id")
    
    if group_id:
        # Check if user is group member
        member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": user_id,
            "is_active": True
        })
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
    else:
        # 1:1 conversation - check if user is sender or recipient
        if user_id not in [parent_message.get("sender_id"), parent_message.get("recipient_id")]:
            raise HTTPException(status_code=403, detail="No access to this conversation")
    
    # Validate content
    content = reply_data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message content cannot be empty")
    
    if len(content) > 5000:
        raise HTTPException(status_code=400, detail="Message exceeds maximum length of 5000 characters")
    
    # Create reply message
    message_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    message_doc = {
        "id": message_id,
        "sender_id": user_id,
        "recipient_id": recipient_id,
        "group_id": group_id,
        "content": content,
        "media_urls": reply_data.media_urls or [],
        "created_at": now,
        "delivered_at": None,
        "read_at": None,
        "edited_at": None,
        "deleted_by_sender": False,
        "deleted_by_recipient": False,
        "reactions": [],
        "parent_message_id": reply_data.parent_message_id
    }
    
    await db.messages.insert_one(message_doc)
    
    # Update parent message reply count
    await db.messages.update_one(
        {"id": reply_data.parent_message_id},
        {"$inc": {"reply_count": 1}}
    )
    
    # Send real-time notification
    if group_id:
        members = await db.group_members.find(
            {"group_id": group_id, "is_active": True},
            {"user_id": 1}
        ).to_list(None)
        
        for member in members:
            if member["user_id"] != user_id:
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=member["user_id"],
                        event="group_message_sent",
                        channel=f"user:{member['user_id']}",
                        data={
                            "message_id": message_id,
                            "group_id": group_id,
                            "sender_id": user_id,
                            "sender_name": current_user["full_name"],
                            "sender_avatar": current_user.get("avatar_url"),
                            "content": content,
                            "parent_message_id": reply_data.parent_message_id,
                            "created_at": now
                        }
                    )
                )
    else:
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=recipient_id,
                event=EventType.MESSAGE_RECEIVED.value,
                channel=f"user:{recipient_id}",
                data={
                    "message_id": message_id,
                    "sender_id": user_id,
                    "sender_name": current_user["full_name"],
                    "sender_avatar": current_user.get("avatar_url"),
                    "content": content,
                    "parent_message_id": reply_data.parent_message_id,
                    "created_at": now
                }
            )
        )
    
    return MessageResponse(
        id=message_id,
        sender_id=user_id,
        recipient_id=recipient_id,
        group_id=group_id,
        content=content,
        media_urls=reply_data.media_urls or [],
        created_at=now,
        delivered_at=None,
        read_at=None,
        edited_at=None,
        deleted_by_sender=False,
        deleted_by_recipient=False,
        reactions=[],
        parent_message_id=reply_data.parent_message_id,
        pinned=False,
        delivery_status="sent"
    )


@router.post("/messages/{message_id}/pin", response_model=dict)
async def pin_message(
    message_id: str,
    pin_data: MessagePin,
    current_user: dict = Depends(get_current_user)
):
    """Pin or unpin a message"""
    user_id = current_user["id"]
    
    # Get message
    message = await db.messages.find_one({"id": message_id})
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check access
    group_id = message.get("group_id")
    if group_id:
        # For groups, check if user is member
        member = await db.group_members.find_one({
            "group_id": group_id,
            "user_id": user_id,
            "is_active": True
        })
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
    else:
        # For 1:1, check if user is sender or recipient
        if user_id not in [message.get("sender_id"), message.get("recipient_id")]:
            raise HTTPException(status_code=403, detail="No access to this message")
    
    # Update pin status
    now = datetime.now(timezone.utc).isoformat()
    if pin_data.pinned:
        await db.messages.update_one(
            {"id": message_id},
            {"$set": {
                "pinned": True,
                "pinned_at": now,
                "pinned_by": user_id
            }}
        )
    else:
        await db.messages.update_one(
            {"id": message_id},
            {"$unset": {"pinned": "", "pinned_at": "", "pinned_by": ""}}
        )
    
    # Send notification
    if group_id:
        asyncio.create_task(
            realtime_manager.broadcast_to_channel(
                channel=f"group:{group_id}",
                event="message_pinned" if pin_data.pinned else "message_unpinned",
                data={
                    "message_id": message_id,
                    "group_id": group_id,
                    "user_id": user_id,
                    "pinned": pin_data.pinned,
                    "pinned_at": now if pin_data.pinned else None
                }
            )
        )
    
    return {
        "message": f"Message {'pinned' if pin_data.pinned else 'unpinned'} successfully",
        "pinned": pin_data.pinned
    }


@router.get("/groups/{group_id}/pinned", response_model=List[dict])
async def get_pinned_messages(
    group_id: str,
    current_user: dict = Depends(get_current_user),
    limit: int = 10
):
    """Get pinned messages for a group"""
    user_id = current_user["id"]
    
    # Check if user is member
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this group")
    
    # Get pinned messages
    pinned_messages = await db.messages.find(
        {
            "group_id": group_id,
            "pinned": True,
            "deleted_by_sender": False
        },
        {"_id": 0}
    ).sort("pinned_at", -1).limit(limit).to_list(limit)
    
    # Enrich with sender info
    result = []
    for msg in pinned_messages:
        sender = await db.users.find_one(
            {"id": msg["sender_id"]},
            {"_id": 0, "full_name": 1, "avatar_url": 1}
        )
        result.append({
            **msg,
            "sender_name": sender.get("full_name") if sender else "Unknown",
            "sender_avatar": sender.get("avatar_url") if sender else None
        })
    
    return result


# ============== CONVERSATION MANAGEMENT ==============

@router.put("/conversations/{conversation_id}/mute", response_model=dict)
async def mute_conversation(
    conversation_id: str,
    mute_data: ConversationMute,
    current_user: dict = Depends(get_current_user)
):
    """Mute or unmute a conversation"""
    user_id = current_user["id"]
    
    # Validate conversation exists (user or group)
    other_user = await db.users.find_one({"id": conversation_id}, {"_id": 0})
    group = await db.groups.find_one({"id": conversation_id, "is_active": True})
    
    if not other_user and not group:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # For groups, verify membership
    if group:
        member = await db.group_members.find_one({
            "group_id": conversation_id,
            "user_id": user_id,
            "is_active": True
        })
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this group")
    
    # Store mute setting in user preferences (could be in separate collection)
    # For simplicity, we'll store in a new collection: conversation_settings
    setting_doc = {
        "user_id": user_id,
        "conversation_id": conversation_id,
        "muted": mute_data.muted,
        "mute_duration": mute_data.mute_duration,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.conversation_settings.update_one(
        {"user_id": user_id, "conversation_id": conversation_id},
        {"$set": setting_doc},
        upsert=True
    )
    
    return {
        "message": f"Conversation {'muted' if mute_data.muted else 'unmuted'}",
        "muted": mute_data.muted,
        "conversation_id": conversation_id
    }


@router.put("/conversations/{conversation_id}/archive", response_model=dict)
async def archive_conversation(
    conversation_id: str,
    archive_data: ConversationArchive,
    current_user: dict = Depends(get_current_user)
):
    """Archive or unarchive a conversation"""
    user_id = current_user["id"]
    
    # Validate conversation exists
    other_user = await db.users.find_one({"id": conversation_id}, {"_id": 0})
    group = await db.groups.find_one({"id": conversation_id, "is_active": True})
    
    if not other_user and not group:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Store archive setting
    setting_doc = {
        "user_id": user_id,
        "conversation_id": conversation_id,
        "archived": archive_data.archived,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.conversation_settings.update_one(
        {"user_id": user_id, "conversation_id": conversation_id},
        {"$set": setting_doc},
        upsert=True
    )
    
    return {
        "message": f"Conversation {'archived' if archive_data.archived else 'unarchived'}",
        "archived": archive_data.archived,
        "conversation_id": conversation_id
    }


@router.get("/conversations/settings", response_model=List[dict])
async def get_conversation_settings(
    current_user: dict = Depends(get_current_user)
):
    """Get user's conversation settings (muted, archived)"""
    user_id = current_user["id"]
    
    settings = await db.conversation_settings.find(
        {"user_id": user_id}
    ).to_list(100)
    
    # Remove _id field
    for s in settings:
        s.pop("_id", None)
    
    return settings


# ============== MESSAGE DELIVERY TRACKING ==============

@router.post("/delivery/update")
async def update_delivery_status(
    data: dict,  # {"message_ids": [...], "status": "delivered"}
    current_user: dict = Depends(get_current_user)
):
    """Update delivery status for messages (for multi-device sync)"""
    user_id = current_user["id"]
    message_ids = data.get("message_ids", [])
    status = data.get("status", "delivered")
    
    if not message_ids:
        raise HTTPException(status_code=400, detail="message_ids required")
    
    # Update delivered_at for messages
    if status == "delivered":
        now = datetime.now(timezone.utc).isoformat()
        result = await db.messages.update_many(
            {
                "id": {"$in": message_ids},
                "recipient_id": user_id
            },
            {"$set": {"delivered_at": now}}
        )
    
    return {"updated": len(message_ids)}


# ============== GROUP INVITE LINKS ==============

@router.post("/groups/{group_id}/invite-link", response_model=dict)
async def generate_invite_link(
    group_id: str,
    invite_data: GroupInviteLink,
    current_user: dict = Depends(get_current_user)
):
    """Generate an invite link for a group"""
    user_id = current_user["id"]
    
    # Check if user is admin
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "is_active": True
    })
    if not member:
        raise HTTPException(status_code=403, detail="Only group admins can generate invite links")
    
    # Generate unique invite code
    invite_code = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    
    # Store invite link
    invite_doc = {
        "id": str(uuid.uuid4()),
        "group_id": group_id,
        "code": invite_code,
        "created_by": user_id,
        "created_at": now,
        "max_uses": invite_data.max_uses,
        "expires_at": invite_data.expires_at,
        "uses_count": 0,
        "is_active": True
    }
    
    await db.group_invite_links.insert_one(invite_doc)
    
    # Generate full URL (would be configured from settings)
    base_url = "https://gcn.com"
    invite_url = f"{base_url}/join-group?code={invite_code}"
    
    return {
        "invite_code": invite_code,
        "invite_url": invite_url,
        "expires_at": invite_data.expires_at,
        "max_uses": invite_data.max_uses
    }


@router.post("/groups/join/{invite_code}", response_model=dict)
async def join_group_by_invite(
    invite_code: str,
    current_user: dict = Depends(get_current_user)
):
    """Join a group using an invite link/code"""
    user_id = current_user["id"]
    
    # Find invite link
    invite = await db.group_invite_links.find_one({
        "code": invite_code,
        "is_active": True
    })
    
    if not invite:
        raise HTTPException(status_code=404, detail="Invalid or expired invite link")
    
    # Check expiration
    if invite.get("expires_at"):
        expires = datetime.fromisoformat(invite["expires_at"])
        if datetime.now(timezone.utc) > expires:
            raise HTTPException(status_code=400, detail="Invite link has expired")
    
    # Check max uses
    if invite.get("max_uses") and invite.get("uses_count", 0) >= invite["max_uses"]:
        raise HTTPException(status_code=400, detail="Invite link has reached maximum uses")
    
    group_id = invite["group_id"]
    
    # Check if already a member
    existing_member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "is_active": True
    })
    if existing_member:
        raise HTTPException(status_code=400, detail="Already a member of this group")
    
    # Add user to group
    now = datetime.now(timezone.utc).isoformat()
    member_doc = {
        "id": str(uuid.uuid4()),
        "group_id": group_id,
        "user_id": user_id,
        "role": "member",  # Default role
        "joined_at": now,
        "is_active": True,
        "left_at": None,
        "last_read_at": now
    }
    
    await db.group_members.insert_one(member_doc)
    
    # Update invite uses count
    await db.group_invite_links.update_one(
        {"id": invite["id"]},
        {"$inc": {"uses_count": 1}}
    )
    
    # Get group info
    group = await db.groups.find_one({"id": group_id})
    
    # Send real-time notification to group members
    members = await db.group_members.find(
        {"group_id": group_id, "is_active": True},
        {"user_id": 1}
    ).to_list(None)
    
    for member in members:
        if member["user_id"] != user_id:
            asyncio.create_task(
                realtime_manager.send_to_user(
                    user_id=member["user_id"],
                    event="group_member_joined",
                    channel=f"user:{member['user_id']}",
                    data={
                        "group_id": group_id,
                        "user_id": user_id,
                        "user_name": current_user["full_name"],
                        "joined_at": now
                    }
                )
            )
    
    return {
        "message": "Successfully joined group",
        "group_id": group_id,
        "group_name": group.get("name") if group else None
    }


# ============== GROUP AVATAR UPLOAD ==============

@router.post("/groups/{group_id}/avatar", response_model=dict)
async def upload_group_avatar(
    group_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload group avatar"""
    user_id = current_user["id"]
    
    # Check if user is admin
    member = await db.group_members.find_one({
        "group_id": group_id,
        "user_id": user_id,
        "role": "admin",
        "is_active": True
    })
    if not member:
        raise HTTPException(status_code=403, detail="Only group admins can upload avatar")
    
    # Validate file type (images only)
    allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size (max 5MB for avatar)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Max size is 5MB")
    
    # Generate unique path
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    file_path = f"groups/avatars/{group_id}/{uuid.uuid4()}.{ext}"
    
    try:
        result = put_object(file_path, content, file.content_type)
        avatar_url = get_public_url(file_path)
        
        # Update group avatar
        await db.groups.update_one(
            {"id": group_id},
            {"$set": {"avatar_url": avatar_url, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        return {
            "message": "Group avatar uploaded successfully",
            "avatar_url": avatar_url
        }
    except Exception as e:
        logger.error(f"Avatar upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload avatar: {str(e)}")


# ============== MESSAGE DRAFTS ==============

@router.post("/drafts", response_model=dict)
async def save_draft(
    draft_data: DraftCreate,
    current_user: dict = Depends(get_current_user)
):
    """Save a message draft"""
    user_id = current_user["id"]
    
    draft_doc = {
        "user_id": user_id,
        "conversation_id": draft_data.conversation_id,
        "content": draft_data.content,
        "media_urls": draft_data.media_urls or [],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Upsert draft (one draft per conversation per user)
    await db.message_drafts.update_one(
        {"user_id": user_id, "conversation_id": draft_data.conversation_id},
        {"$set": draft_doc},
        upsert=True
    )
    
    return {"message": "Draft saved"}


@router.get("/drafts/{conversation_id}", response_model=dict)
async def get_draft(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get saved draft for a conversation"""
    user_id = current_user["id"]
    
    draft = await db.message_drafts.find_one({
        "user_id": user_id,
        "conversation_id": conversation_id
    })
    
    if not draft:
        return {"content": "", "media_urls": []}
    
    return {
        "content": draft.get("content", ""),
        "media_urls": draft.get("media_urls", []),
        "updated_at": draft.get("updated_at")
    }


@router.delete("/drafts/{conversation_id}")
async def delete_draft(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a draft"""
    user_id = current_user["id"]
    
    await db.message_drafts.delete_one({
        "user_id": user_id,
        "conversation_id": conversation_id
    })
    
    return {"message": "Draft deleted"}


# ============== ONLINE PRESENCE ==============

@router.post("/presence", response_model=dict)
async def update_presence(
    status_data: OnlineStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update user's online status"""
    user_id = current_user["id"]
    
    # Store in Redis with TTL (30 seconds for away, 5 minutes for offline auto)
    status = status_data.status
    now = datetime.now(timezone.utc).isoformat()
    
    # Store in Redis with appropriate TTL
    key = f"user:presence:{user_id}"
    value = json.dumps({
        "status": status,
        "last_seen": now,
        "user_id": user_id
    })
    
    if status == "online":
        # Set with no expiration - will be cleared on disconnect
        await cache_manager.redis.set(key, value)
    elif status == "away":
        # Set 5 minute expiry
        await cache_manager.redis.setex(key, 300, value)
    else:  # offline or busy
        # Set 30 second expiry for offline
        await cache_manager.redis.setex(key, 30, value)
    
    # Broadcast to relevant users (friends/connections)
    # This would require fetching user's connections
    # For now, just update the presence
    
    return {"status": status, "updated_at": now}


@router.get("/presence/{user_id}", response_model=UserPresence)
async def get_presence(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get user's online presence status"""
    # Check Redis first
    key = f"user:presence:{user_id}"
    cached = await cache_manager.redis.get(key)
    
    if cached:
        data = json.loads(cached)
        return UserPresence(
            user_id=user_id,
            status=data["status"],
            last_seen=data["last_seen"]
        )
    
    # If not in Redis, user is offline or unknown
    # Return offline with current timestamp
    return UserPresence(
        user_id=user_id,
        status="offline",
        last_seen=datetime.now(timezone.utc).isoformat()
    )


@router.get("/presence/bulk", response_model=List[UserPresence])
async def get_bulk_presence(
    user_ids: List[str] = Query(...),
    current_user: dict = Depends(get_current_user)
):
    """Get presence for multiple users at once"""
    results = []
    
    for user_id in user_ids:
        key = f"user:presence:{user_id}"
        cached = await cache_manager.redis.get(key)
        
        if cached:
            data = json.loads(cached)
            results.append(UserPresence(
                user_id=user_id,
                status=data["status"],
                last_seen=data["last_seen"]
            ))
        else:
            results.append(UserPresence(
                user_id=user_id,
                status="offline",
                last_seen=datetime.now(timezone.utc).isoformat()
            ))
    
    return results


# ============== ENHANCED READ RECEIPTS ==============

@router.put("/read/bulk")
async def mark_multiple_read(
    read_data: dict,  # {"message_ids": [...], "conversation_id": "..."}
    current_user: dict = Depends(get_current_user)
):
    """Mark multiple messages as read (bulk operation)"""
    user_id = current_user["id"]
    message_ids = read_data.get("message_ids", [])
    conversation_id = read_data.get("conversation_id")
    
    if not message_ids:
        raise HTTPException(status_code=400, detail="message_ids required")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Mark messages as read
    result = await db.messages.update_many(
        {
            "id": {"$in": message_ids},
            "recipient_id": user_id,
            "read_at": None
        },
        {"$set": {"read_at": now}}
    )
    
    marked_count = result.modified_count
    
    # Update last_read_at for conversation
    if conversation_id:
        # Check if it's a group
        group = await db.groups.find_one({"id": conversation_id})
        if group:
            await db.group_members.update_one(
                {"group_id": conversation_id, "user_id": user_id},
                {"$set": {"last_read_at": now}}
            )
    
    # Send read receipt notifications
    # Get one message to determine conversation
    if message_ids:
        sample_msg = await db.messages.find_one({"id": message_ids[0]})
        if sample_msg:
            if sample_msg.get("group_id"):
                asyncio.create_task(
                    realtime_manager.broadcast_to_channel(
                        channel=f"group:{sample_msg['group_id']}",
                        event="messages_read",
                        data={
                            "message_ids": message_ids,
                            "reader_id": user_id,
                            "read_at": now
                        }
                    )
                )
            else:
                asyncio.create_task(
                    realtime_manager.send_to_user(
                        user_id=sample_msg.get("sender_id"),
                        event="messages_read",
                        channel=f"user:{sample_msg.get('sender_id')}",
                        data={
                            "message_ids": message_ids,
                            "reader_id": user_id,
                            "read_at": now
                        }
                    )
                )
    
    return {
        "message": f"Marked {marked_count} messages as read",
        "marked_count": marked_count
    }


