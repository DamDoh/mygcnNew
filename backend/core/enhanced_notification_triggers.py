"""
Enhanced Notification Triggers for GCN
Adds push notifications for message reactions, calendar events, and other triggers
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

logger = logging.getLogger(__name__)


class NotificationTrigger:
    """
    Handles enhanced notification triggers with intelligent push scheduling
    """
    
    def __init__(self, db, intelligent_scheduler):
        self.db = db
        self.scheduler = intelligent_scheduler
    
    async def notify_message_reaction(
        self,
        message_id: str,
        reactor_user_id: str,
        reactor_name: str,
        reaction: str,
        message_sender_id: str,
        message_content: str,
        conversation_id: Optional[str] = None
    ) -> bool:
        """
        Send notification when someone reacts to a message
        
        Args:
            message_id: ID of the message
            reactor_user_id: User who added the reaction
            reactor_name: Name of the reactor
            reaction: Emoji reaction
            message_sender_id: Original message sender
            message_content: Content of the original message
            conversation_id: Optional conversation/group ID
        """
        try:
            # Don't notify if reactor is the sender
            if reactor_user_id == message_sender_id:
                return False
            
            # Get message sender's preferences
            prefs = await self.db.notification_preferences.find_one(
                {"user_id": message_sender_id}
            )
            
            if not prefs or not prefs.get("reactions_push", True):
                return False
            
            # Build notification
            title = "New Reaction"
            body = f"{reactor_name} reacted with {reaction} to your message"
            
            # Truncate message preview
            if message_content:
                preview = message_content[:50] + "..." if len(message_content) > 50 else message_content
                body += f": \"{preview}\""
            
            # Schedule with HIGH priority (reactions are time-sensitive)
            data = {
                "type": "message_reaction",
                "message_id": message_id,
                "reactor_id": reactor_user_id,
                "reactor_name": reactor_name,
                "reaction": reaction,
                "conversation_id": conversation_id
            }
            
            success = await self.scheduler.schedule_notification(
                user_id=message_sender_id,
                title=title,
                body=body,
                notification_type="message_reaction",
                priority=NotificationPriority.HIGH,
                data=data,
                tag=f"reaction-{message_id}",
                thread_id=f"message-{message_id}",
                require_interaction=False,
                renotify=False
            )
            
            if success:
                logger.info(f"Sent reaction notification to user {message_sender_id} from {reactor_user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending reaction notification: {e}")
            return False
    
    async def notify_event_created(
        self,
        event_id: str,
        event_title: str,
        organizer_id: str,
        organizer_name: str,
        event_date: str,
        event_type: str
    ) -> List[str]:
        """
        Notify relevant users when a new event is created
        Returns list of notified user IDs
        """
        notified_users = []
        
        try:
            # Get all users who want event update notifications
            # and match the event's sector/visibility criteria
            # For now, notify all users with event_updates_push enabled
            
            prefs_cursor = self.db.notification_preferences.find(
                {"event_updates_push": True}
            )
            
            async for pref in prefs_cursor:
                user_id = pref["user_id"]
                
                # Check if user wants this type of event notification
                # Could filter by event type, sector, etc.
                
                title = "New Event Created"
                body = f"{organizer_name} created \"{event_title}\""
                
                data = {
                    "type": "event_created",
                    "event_id": event_id,
                    "organizer_id": organizer_id,
                    "event_title": event_title,
                    "event_date": event_date,
                    "event_type": event_type
                }
                
                success = await self.scheduler.schedule_notification(
                    user_id=user_id,
                    title=title,
                    body=body,
                    notification_type="event_created",
                    priority=NotificationPriority.MEDIUM,
                    data=data,
                    tag=f"event-{event_id}",
                    thread_id=f"event-{event_id}",
                    require_interaction=False,
                    renotify=False
                )
                
                if success:
                    notified_users.append(user_id)
            
            logger.info(f"Notified {len(notified_users)} users about new event {event_id}")
            return notified_users
            
        except Exception as e:
            logger.error(f"Error notifying about event creation: {e}")
            return []
    
    async def notify_event_updated(
        self,
        event_id: str,
        event_title: str,
        updater_id: str,
        updater_name: str,
        changes: Dict[str, Any]
    ) -> List[str]:
        """Notify attendees when an event is updated"""
        notified_users = []
        
        try:
            # Get all attendees (ticket holders, RSVPs)
            attendees = await self._get_event_attendees(event_id)
            
            for attendee in attendees:
                user_id = attendee["user_id"]
                
                # Check user preferences
                prefs = await self.db.notification_preferences.find_one(
                    {"user_id": user_id}
                )
                
                if not prefs or not prefs.get("event_updates_push", True):
                    continue
                
                # Build notification based on changes
                change_summary = self._summarize_changes(changes)
                title = "Event Updated"
                body = f"{event_title}: {change_summary}"
                
                data = {
                    "type": "event_updated",
                    "event_id": event_id,
                    "updater_id": updater_id,
                    "updater_name": updater_name,
                    "changes": changes
                }
                
                success = await self.scheduler.schedule_notification(
                    user_id=user_id,
                    title=title,
                    body=body,
                    notification_type="event_updated",
                    priority=NotificationPriority.MEDIUM,
                    data=data,
                    tag=f"event-{event_id}",
                    thread_id=f"event-{event_id}",
                    require_interaction=False,
                    renotify=False
                )
                
                if success:
                    notified_users.append(user_id)
            
            logger.info(f"Notified {len(notified_users)} attendees about event update {event_id}")
            return notified_users
            
        except Exception as e:
            logger.error(f"Error notifying about event update: {e}")
            return []
    
    async def notify_event_cancelled(
        self,
        event_id: str,
        event_title: str,
        canceller_id: str,
        canceller_name: str,
        reason: Optional[str] = None
    ) -> List[str]:
        """Notify attendees when an event is cancelled"""
        notified_users = []
        
        try:
            attendees = await self._get_event_attendees(event_id)
            
            for attendee in attendees:
                user_id = attendee["user_id"]
                
                prefs = await self.db.notification_preferences.find_one(
                    {"user_id": user_id}
                )
                
                if not prefs or not prefs.get("event_updates_push", True):
                    continue
                
                title = "Event Cancelled"
                body = f"\"{event_title}\" has been cancelled"
                if reason:
                    body += f": {reason}"
                
                data = {
                    "type": "event_cancelled",
                    "event_id": event_id,
                    "canceller_id": canceller_id,
                    "canceller_name": canceller_name,
                    "reason": reason
                }
                
                success = await self.scheduler.schedule_notification(
                    user_id=user_id,
                    title=title,
                    body=body,
                    notification_type="event_cancelled",
                    priority=NotificationPriority.HIGH,  # Cancellations are urgent
                    data=data,
                    tag=f"event-{event_id}-cancelled",
                    thread_id=f"event-{event_id}",
                    require_interaction=True,  # Require attention
                    renotify=True
                )
                
                if success:
                    notified_users.append(user_id)
            
            logger.info(f"Notified {len(notified_users)} attendees about event cancellation {event_id}")
            return notified_users
            
        except Exception as e:
            logger.error(f"Error notifying about event cancellation: {e}")
            return []
    
    async def notify_event_reminder(
        self,
        event_id: str,
        event_title: str,
        event_start: str,
        user_id: str,
        reminder_type: str  # "24h" or "1h"
    ) -> bool:
        """Send event reminder to a user"""
        try:
            prefs = await self.db.notification_preferences.find_one(
                {"user_id": user_id}
            )
            
            if not prefs:
                return False
            
            # Check reminder preferences
            if not prefs.get("event_reminders_push", True):
                return False
            
            if reminder_type == "24h" and not prefs.get("reminder_24h_push", True):
                return False
            
            if reminder_type == "1h" and not prefs.get("reminder_1h_push", True):
                return False
            
            # Parse event start time
            try:
                start_dt = datetime.fromisoformat(event_start.replace('Z', '+00:00'))
                time_str = start_dt.strftime("%I:%M %p")
                date_str = start_dt.strftime("%B %d")
            except:
                time_str = "scheduled time"
                date_str = ""
            
            if reminder_type == "24h":
                title = "Event Tomorrow"
                body = f"\"{event_title}\" is tomorrow at {time_str}"
            else:
                title = "Event Starting Soon"
                body = f"\"{event_title}\" starts in 1 hour at {time_str}"
            
            data = {
                "type": "event_reminder",
                "event_id": event_id,
                "reminder_type": reminder_type,
                "event_start": event_start
            }
            
            # Reminders should respect quiet hours and activity
            success = await self.scheduler.schedule_notification(
                user_id=user_id,
                title=title,
                body=body,
                notification_type="event_reminder",
                priority=NotificationPriority.HIGH,  # Reminders are time-sensitive
                data=data,
                tag=f"event-{event_id}-reminder-{reminder_type}",
                thread_id=f"event-{event_id}",
                require_interaction=False,
                renotify=False
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending event reminder: {e}")
            return False
    
    async def notify_rsvp(
        self,
        event_id: str,
        event_title: str,
        user_id: str,
        attendee_id: str,
        attendee_name: str,
        rsvp_status: str  # "going", "maybe", "not_going"
    ) -> bool:
        """Notify event organizer when someone RSVPs"""
        try:
            # Get event organizer
            event = await self.db.events.find_one({"id": event_id})
            if not event:
                return False
            
            organizer_id = event.get("organizer_id")
            if not organizer_id or organizer_id == attendee_id:
                return False  # Don't notify if user is organizer
            
            # Check organizer's preferences
            prefs = await self.db.notification_preferences.find_one(
                {"user_id": organizer_id}
            )
            
            if not prefs or not prefs.get("event_rsvps_push", True):
                return False
            
            # Build message
            status_text = {
                "going": "is going",
                "maybe": "might go",
                "not_going": "is not going"
            }.get(rsvp_status, "responded")
            
            title = "New RSVP"
            body = f"{attendee_name} {status_text} to \"{event_title}\""
            
            data = {
                "type": "event_rsvp",
                "event_id": event_id,
                "attendee_id": attendee_id,
                "attendee_name": attendee_name,
                "rsvp_status": rsvp_status
            }
            
            success = await self.scheduler.schedule_notification(
                user_id=organizer_id,
                title=title,
                body=body,
                notification_type="event_rsvp",
                priority=NotificationPriority.MEDIUM,
                data=data,
                tag=f"event-{event_id}-rsvp",
                thread_id=f"event-{event_id}",
                require_interaction=False,
                renotify=False
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending RSVP notification: {e}")
            return False
    
    async def _get_event_attendees(self, event_id: str) -> List[Dict]:
        """Get all attendees of an event"""
        attendees = []
        
        try:
            # Get ticket holders
            tickets = await self.db.tickets.find(
                {"event_id": event_id, "status": "valid"}
            ).to_list(10000)
            
            for ticket in tickets:
                if ticket.get("user_id"):
                    attendees.append({
                        "user_id": ticket["user_id"],
                        "ticket_id": ticket["id"]
                    })
            
            # Could also include RSVPs without tickets
            # ...
            
            return attendees
            
        except Exception as e:
            logger.error(f"Error getting event attendees: {e}")
            return []
    
    def _summarize_changes(self, changes: Dict[str, Any]) -> str:
        """Create human-readable summary of event changes"""
        summaries = []
        
        field_names = {
            "title": "title",
            "description": "description",
            "starts_at": "start time",
            "ends_at": "end time",
            "location_name": "location",
            "format": "format"
        }
        
        for field, change in changes.items():
            if field in field_names:
                summaries.append(f"{field_names[field]} changed")
        
        if not summaries:
            return "Some details were updated"
        
        if len(summaries) == 1:
            return summaries[0]
        elif len(summaries) == 2:
            return f"{summaries[0]} and {summaries[1]}"
        else:
            return f"{summaries[0]} and {len(summaries)-1} other changes"


# Global instance
enhanced_triggers = None

async def initialize_enhanced_triggers(db, intelligent_scheduler):
    """Initialize the enhanced notification triggers"""
    global enhanced_triggers
    enhanced_triggers = NotificationTrigger(db, intelligent_scheduler)
    return enhanced_triggers
