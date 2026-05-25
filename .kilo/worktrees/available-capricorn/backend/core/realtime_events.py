"""
GCN Real-Time Event Handlers
Event handlers for all real-time features in the Global Council Network

Features:
1. Live Feed Updates
2. Notification Bell
3. Mission Updates
4. Event & Meeting Reminders
5. Council Room Live Presence
6. Connection & Skill-Match Suggestions
7. Trust Score & Points

Author: GCN Development Team
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from core.database import db
from core.realtime_manager import realtime_manager, EventType

logger = logging.getLogger(__name__)


# ============== FEED EVENT HANDLERS ==============

async def handle_new_feed_post(post_data: Dict[str, Any]):
    """
    Handle new feed post - broadcast to global feed channel
    Event: feed:new_post
    """
    post_id = post_data.get("post_id")
    author = post_data.get("author", {})
    
    event_data = {
        "post_id": post_id,
        "author": author,
        "content_preview": post_data.get("content_preview", "")[:200],
        "media_urls": post_data.get("media_urls", []),
        "created_at": post_data.get("created_at", datetime.now(timezone.utc).isoformat())
    }
    
    # Broadcast to global feed
    await realtime_manager.broadcast_to_feed(
        event=EventType.FEED_NEW_POST,
        data=event_data
    )
    
    logger.info(f"Broadcast feed:new_post for post {post_id}")


async def handle_feed_post_liked(post_id: str, user_id: str, user_name: str):
    """
    Handle post liked event
    Event: feed:post_liked
    """
    event_data = {
        "post_id": post_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "liked_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to global feed
    await realtime_manager.broadcast_to_feed(
        event=EventType.FEED_POST_LIKED,
        data=event_data
    )
    
    logger.info(f"Broadcast feed:post_liked for post {post_id}")


async def handle_feed_post_commented(post_id: str, user_id: str, user_name: str, comment_preview: str):
    """
    Handle post commented event
    Event: feed:post_commented
    """
    event_data = {
        "post_id": post_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "comment_preview": comment_preview[:100],
        "commented_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to global feed
    await realtime_manager.broadcast_to_feed(
        event=EventType.FEED_POST_COMMENTED,
        data=event_data
    )
    
    logger.info(f"Broadcast feed:post_commented for post {post_id}")


# ============== NOTIFICATION EVENT HANDLERS ==============

async def handle_new_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    metadata: Optional[Dict] = None
):
    """
    Handle new notification - send to user's personal channel
    Event: notification:new
    """
    notification_data = {
        "id": f"notif_{datetime.now(timezone.utc).timestamp()}",
        "type": notification_type,
        "title": title,
        "message": message,
        "link": link or "",
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read": False
    }
    
    # Send to specific user's channel
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.NOTIFICATION_NEW,
        channel=f"user:{user_id}",
        data=notification_data
    )
    
    logger.info(f"Sent notification:new to user {user_id}: {title}")


async def handle_notification_read(user_id: str, notification_id: str):
    """
    Handle notification read event
    Event: notification:read
    """
    event_data = {
        "notification_id": notification_id,
        "read_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.NOTIFICATION_READ,
        channel=f"user:{user_id}",
        data=event_data
    )


# ============== MISSION EVENT HANDLERS ==============

async def handle_mission_progress_updated(
    mission_id: str,
    progress_percent: int,
    updated_by: str,
    updated_by_name: str
):
    """
    Handle mission progress update
    Event: mission:progress_updated
    """
    event_data = {
        "mission_id": mission_id,
        "progress_percent": progress_percent,
        "updated_by": {
            "id": updated_by,
            "name": updated_by_name
        },
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to mission channel
    await realtime_manager.broadcast_to_mission(
        mission_id=mission_id,
        event=EventType.MISSION_PROGRESS_UPDATED,
        data=event_data
    )
    
    logger.info(f"Broadcast mission:progress_updated for mission {mission_id}")


async def handle_mission_member_joined(
    mission_id: str,
    user_id: str,
    user_name: str,
    avatar_initials: str
):
    """
    Handle new member joined mission
    Event: mission:member_joined
    """
    event_data = {
        "mission_id": mission_id,
        "user": {
            "id": user_id,
            "name": user_name,
            "avatar_initials": avatar_initials
        },
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to mission channel
    await realtime_manager.broadcast_to_mission(
        mission_id=mission_id,
        event=EventType.MISSION_MEMBER_JOINED,
        data=event_data
    )
    
    logger.info(f"Broadcast mission:member_joined for mission {mission_id}")


async def handle_mission_status_changed(
    mission_id: str,
    old_status: str,
    new_status: str,
    changed_by: str,
    changed_by_name: str
):
    """
    Handle mission status change
    Event: mission:status_changed
    """
    event_data = {
        "mission_id": mission_id,
        "old_status": old_status,
        "new_status": new_status,
        "changed_by": {
            "id": changed_by,
            "name": changed_by_name
        },
        "changed_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to mission channel
    await realtime_manager.broadcast_to_mission(
        mission_id=mission_id,
        event=EventType.MISSION_STATUS_CHANGED,
        data=event_data
    )
    
    logger.info(f"Broadcast mission:status_changed for mission {mission_id}: {old_status} -> {new_status}")


# ============== REMINDER EVENT HANDLERS ==============

async def handle_reminder_status_changed(
    user_id: str,
    reminder_id: str,
    event_title: str,
    new_status: str,  # "upcoming", "starting_soon", "live", "ended"
    time_until_start: Optional[int] = None  # minutes
):
    """
    Handle reminder status change
    Event: reminder:status_changed
    """
    event_data = {
        "reminder_id": reminder_id,
        "event_title": event_title,
        "new_status": new_status,
        "time_until_start": time_until_start,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.REMINDER_STATUS_CHANGED,
        channel=f"user:{user_id}",
        data=event_data
    )
    
    logger.info(f"Sent reminder:status_changed to user {user_id}: {event_title} -> {new_status}")


async def handle_event_starting(
    user_id: str,
    reminder_id: str,
    event_title: str,
    meeting_link: Optional[str] = None
):
    """
    Handle event about to start (15 min, 5 min, start time)
    Event: reminder:event_starting
    """
    event_data = {
        "reminder_id": reminder_id,
        "event_title": event_title,
        "meeting_link": meeting_link or "",
        "started_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.REMINDER_EVENT_STARTING,
        channel=f"user:{user_id}",
        data=event_data
    )
    
    logger.info(f"Sent reminder:event_starting to user {user_id}: {event_title}")


# ============== COUNCIL ROOM EVENT HANDLERS ==============

async def handle_council_user_joined(
    room_id: str,
    user_id: str,
    user_name: str,
    avatar_initials: str
):
    """
    Handle user joined council room
    Event: council:user_joined
    """
    event_data = {
        "room_id": room_id,
        "user": {
            "id": user_id,
            "name": user_name,
            "avatar_initials": avatar_initials
        },
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to council room (exclude the user who joined)
    await realtime_manager.broadcast_to_council(
        room_id=room_id,
        event=EventType.COUNCIL_USER_JOINED,
        data=event_data,
        exclude_user=user_id
    )
    
    logger.info(f"Broadcast council:user_joined for room {room_id}")


async def handle_council_user_left(
    room_id: str,
    user_id: str,
    user_name: str
):
    """
    Handle user left council room
    Event: council:user_left
    """
    event_data = {
        "room_id": room_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "left_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.broadcast_to_council(
        room_id=room_id,
        event=EventType.COUNCIL_USER_LEFT,
        data=event_data
    )
    
    logger.info(f"Broadcast council:user_left for room {room_id}")


async def handle_council_speaking(
    room_id: str,
    user_id: str,
    user_name: str,
    is_speaking: bool
):
    """
    Handle speaking indicator in council room
    Event: council:speaking
    """
    event_data = {
        "room_id": room_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "is_speaking": is_speaking,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to council room (exclude the speaker)
    await realtime_manager.broadcast_to_council(
        room_id=room_id,
        event=EventType.COUNCIL_SPEAKING,
        data=event_data,
        exclude_user=user_id
    )


# ============== PEER MATCH EVENT HANDLERS ==============

async def handle_new_peer_match(
    user_id: str,
    matched_user_id: str,
    matched_user_name: str,
    matched_user_initials: str,
    matched_skills: list
):
    """
    Handle new skill-matched peer
    Event: peers:new_match
    """
    event_data = {
        "matched_user": {
            "id": matched_user_id,
            "name": matched_user_name,
            "avatar_initials": matched_user_initials
        },
        "matched_skills": matched_skills,
        "matched_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.PEERS_NEW_MATCH,
        channel=f"user:{user_id}",
        data=event_data
    )
    
    logger.info(f"Sent peers:new_match to user {user_id}: {matched_user_name}")


# ============== PROFILE EVENT HANDLERS ==============

async def handle_profile_points_updated(
    user_id: str,
    points_earned: int,
    total_points: int,
    reason: str,
    source_id: Optional[str] = None
):
    """
    Handle profile points update
    Event: profile:points_updated
    """
    event_data = {
        "points_earned": points_earned,
        "total_points": total_points,
        "reason": reason,
        "source_id": source_id,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.PROFILE_POINTS_UPDATED,
        channel=f"user:{user_id}",
        data=event_data
    )
    
    logger.info(f"Sent profile:points_updated to user {user_id}: +{points_earned} points")


async def handle_profile_badge_upgraded(
    user_id: str,
    badge_name: str,
    badge_level: str,
    previous_level: Optional[str] = None
):
    """
    Handle profile badge upgrade
    Event: profile:badge_upgraded
    """
    event_data = {
        "badge_name": badge_name,
        "badge_level": badge_level,
        "previous_level": previous_level,
        "upgraded_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.send_to_user(
        user_id=user_id,
        event=EventType.PROFILE_BADGE_UPGRADED,
        channel=f"user:{user_id}",
        data=event_data
    )
    
    logger.info(f"Sent profile:badge_upgraded to user {user_id}: {badge_name} -> {badge_level}")


# ============== HUB EVENT HANDLERS ==============

async def handle_hub_new_member(
    hub_id: str,
    user_id: str,
    user_name: str,
    avatar_initials: str
):
    """
    Handle new member joined hub
    Event: hub:new_member
    """
    event_data = {
        "hub_id": hub_id,
        "user": {
            "id": user_id,
            "name": user_name,
            "avatar_initials": avatar_initials
        },
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.broadcast_to_hub(
        hub_id=hub_id,
        event=EventType.HUB_NEW_MEMBER,
        data=event_data
    )


async def handle_hub_post_created(
    hub_id: str,
    post_id: str,
    author_id: str,
    author_name: str,
    content_preview: str
):
    """
    Handle new post in hub
    Event: hub:post_created
    """
    event_data = {
        "hub_id": hub_id,
        "post_id": post_id,
        "author": {
            "id": author_id,
            "name": author_name
        },
        "content_preview": content_preview[:200],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await realtime_manager.broadcast_to_hub(
        hub_id=hub_id,
        event=EventType.HUB_POST_CREATED,
        data=event_data
    )


# ============== BULK NOTIFICATION HANDLER ==============

async def broadcast_to_multiple_users(user_ids: list, event: str, channel: str, data: Dict):
    """
    Broadcast event to multiple users at once
    Used for announcements and group notifications
    """
    for user_id in user_ids:
        await realtime_manager.send_to_user(
            user_id=user_id,
            event=event,
            channel=channel,
            data=data
        )
    
    logger.info(f"Broadcast {event} to {len(user_ids)} users")


# ============== EVENT EMITTER FACADE ==============

class RealtimeEvents:
    """
    Unified interface for emitting real-time events
    Use this class to emit events from anywhere in the application
    """
    
    # Feed events
    @staticmethod
    async def new_feed_post(post_data: Dict):
        await handle_new_feed_post(post_data)
    
    @staticmethod
    async def post_liked(post_id: str, user_id: str, user_name: str):
        await handle_feed_post_liked(post_id, user_id, user_name)
    
    @staticmethod
    async def post_commented(post_id: str, user_id: str, user_name: str, comment: str):
        await handle_feed_post_commented(post_id, user_id, user_name, comment)
    
    # Notification events
    @staticmethod
    async def new_notification(user_id: str, notification_type: str, title: str, message: str, link: str = None, metadata: Dict = None):
        await handle_new_notification(user_id, notification_type, title, message, link, metadata)
    
    @staticmethod
    async def notification_read(user_id: str, notification_id: str):
        await handle_notification_read(user_id, notification_id)
    
    # Mission events
    @staticmethod
    async def mission_progress(mission_id: str, progress: int, updated_by: str, updated_by_name: str):
        await handle_mission_progress_updated(mission_id, progress, updated_by, updated_by_name)
    
    @staticmethod
    async def mission_member_joined(mission_id: str, user_id: str, user_name: str, initials: str):
        await handle_mission_member_joined(mission_id, user_id, user_name, initials)
    
    @staticmethod
    async def mission_status_changed(mission_id: str, old_status: str, new_status: str, changed_by: str, changed_by_name: str):
        await handle_mission_status_changed(mission_id, old_status, new_status, changed_by, changed_by_name)
    
    # Reminder events
    @staticmethod
    async def reminder_status(user_id: str, reminder_id: str, title: str, status: str, time_until: int = None):
        await handle_reminder_status_changed(user_id, reminder_id, title, status, time_until)
    
    @staticmethod
    async def event_starting(user_id: str, reminder_id: str, title: str, meeting_link: str = None):
        await handle_event_starting(user_id, reminder_id, title, meeting_link)
    
    # Council room events
    @staticmethod
    async def council_user_joined(room_id: str, user_id: str, user_name: str, initials: str):
        await handle_council_user_joined(room_id, user_id, user_name, initials)
    
    @staticmethod
    async def council_user_left(room_id: str, user_id: str, user_name: str):
        await handle_council_user_left(room_id, user_id, user_name)
    
    @staticmethod
    async def council_speaking(room_id: str, user_id: str, user_name: str, speaking: bool):
        await handle_council_speaking(room_id, user_id, user_name, speaking)
    
    # Peer match events
    @staticmethod
    async def new_peer_match(user_id: str, matched_user_id: str, matched_user_name: str, initials: str, skills: list):
        await handle_new_peer_match(user_id, matched_user_id, matched_user_name, initials, skills)
    
    # Profile events
    @staticmethod
    async def points_updated(user_id: str, earned: int, total: int, reason: str, source_id: str = None):
        await handle_profile_points_updated(user_id, earned, total, reason, source_id)
    
    @staticmethod
    async def badge_upgraded(user_id: str, badge_name: str, new_level: str, old_level: str = None):
        await handle_profile_badge_upgraded(user_id, badge_name, new_level, old_level)
    
    # Hub events
    @staticmethod
    async def hub_new_member(hub_id: str, user_id: str, user_name: str, initials: str):
        await handle_hub_new_member(hub_id, user_id, user_name, initials)
    
    @staticmethod
    async def hub_post_created(hub_id: str, post_id: str, author_id: str, author_name: str, content: str):
        await handle_hub_post_created(hub_id, post_id, author_id, author_name, content)
    
    # ============== EVENT REAL-TIME HANDLERS ==============
    
    @staticmethod
    async def event_registration_open(event_id: str, event_title: str):
        """Broadcast when event registration becomes public"""
        await handle_event_registration_open(event_id, event_title)
    
    @staticmethod
    async def event_attendee_joined(event_id: str, user_id: str, user_name: str, initials: str):
        """Broadcast when attendee joins an event"""
        await handle_event_attendee_joined(event_id, user_id, user_name, initials)
    
    @staticmethod
    async def event_attendee_left(event_id: str, user_id: str, user_name: str):
        """Broadcast when attendee leaves an event"""
        await handle_event_attendee_left(event_id, user_id, user_name)
    
    @staticmethod
    async def event_check_in(event_id: str, user_id: str, user_name: str, ticket_type: str):
        """Broadcast when attendee checks in"""
        await handle_event_check_in(event_id, user_id, user_name, ticket_type)
    
    @staticmethod
    async def event_update(event_id: str, event_title: str, update_type: str, update_data: dict):
        """Broadcast event updates (title, time, location changes)"""
        await handle_event_update(event_id, event_title, update_type, update_data)


# ============== EVENT REAL-TIME HANDLER FUNCTIONS ==============

async def handle_event_registration_open(event_id: str, event_title: str):
    """
    Handle event registration becoming public
    Event: event:registration_open
    """
    event_data = {
        "event_id": event_id,
        "event_title": event_title,
        "opened_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to event channel
    await realtime_manager.broadcast_to_channel(
        channel_type=ChannelType.EVENT,
        channel_id=event_id,
        event=EventType.EVENT_REGISTRATION_OPEN,
        data=event_data
    )
    
    logger.info(f"Broadcast event:registration_open for event {event_id}")


async def handle_event_attendee_joined(event_id: str, user_id: str, user_name: str, initials: str):
    """
    Handle attendee joining event
    Event: event:attendee_joined
    """
    event_data = {
        "event_id": event_id,
        "user": {
            "id": user_id,
            "name": user_name,
            "initials": initials
        },
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to event channel
    await realtime_manager.broadcast_to_channel(
        channel_type=ChannelType.EVENT,
        channel_id=event_id,
        event=EventType.EVENT_ATTENDEE_JOINED,
        data=event_data
    )
    
    logger.info(f"Broadcast event:attendee_joined for event {event_id}")


async def handle_event_attendee_left(event_id: str, user_id: str, user_name: str):
    """
    Handle attendee leaving event
    Event: event:attendee_left
    """
    event_data = {
        "event_id": event_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "left_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to event channel
    await realtime_manager.broadcast_to_channel(
        channel_type=ChannelType.EVENT,
        channel_id=event_id,
        event=EventType.EVENT_ATTENDEE_LEFT,
        data=event_data
    )
    
    logger.info(f"Broadcast event:attendee_left for event {event_id}")


async def handle_event_check_in(event_id: str, user_id: str, user_name: str, ticket_type: str):
    """
    Handle attendee check-in
    Event: event:check_in
    """
    event_data = {
        "event_id": event_id,
        "user": {
            "id": user_id,
            "name": user_name
        },
        "ticket_type": ticket_type,
        "checked_in_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to event channel
    await realtime_manager.broadcast_to_channel(
        channel_type=ChannelType.EVENT,
        channel_id=event_id,
        event=EventType.EVENT_CHECK_IN,
        data=event_data
    )
    
    logger.info(f"Broadcast event:check_in for event {event_id}")


async def handle_event_update(event_id: str, event_title: str, update_type: str, update_data: dict):
    """
    Handle event updates
    Event: event:update
    """
    event_data = {
        "event_id": event_id,
        "event_title": event_title,
        "update_type": update_type,
        "updates": update_data,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Broadcast to event channel
    await realtime_manager.broadcast_to_channel(
        channel_type=ChannelType.EVENT,
        channel_id=event_id,
        event=EventType.EVENT_UPDATE,
        data=event_data
    )
    
    logger.info(f"Broadcast event:update for event {event_id}")


# Export singleton
realtime_events = RealtimeEvents()
