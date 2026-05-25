"""
Event Sourcing for GCN
Provides audit trails and temporal queries for critical business events
"""
import logging
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

@dataclass
class DomainEvent:
    """Base domain event class"""
    event_id: str
    event_type: str
    aggregate_id: str
    aggregate_type: str
    event_data: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: str
    version: int = 1

    def __post_init__(self):
        if not self.event_id:
            self.event_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

class EventStore:
    """
    Event store for domain events.
    Provides append-only storage with versioning and metadata.
    """

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str = "domain_events"):
        self.collection = database[collection_name]

    async def append_event(self, event: DomainEvent) -> str:
        """
        Append an event to the event store

        Args:
            event: Domain event to store

        Returns:
            Event ID
        """
        # Convert to dict for storage
        event_dict = asdict(event)

        # Add storage metadata
        event_dict["_id"] = event.event_id
        event_dict["stored_at"] = datetime.now(timezone.utc).isoformat()

        await self.collection.insert_one(event_dict)

        logger.info(f"Event stored: {event.event_type} for {event.aggregate_type}:{event.aggregate_id}")
        return event.event_id

    async def get_events_for_aggregate(
        self,
        aggregate_id: str,
        aggregate_type: str = None,
        from_version: int = 1
    ) -> List[DomainEvent]:
        """
        Get all events for an aggregate

        Args:
            aggregate_id: Aggregate ID
            aggregate_type: Optional aggregate type filter
            from_version: Starting version number

        Returns:
            List of domain events
        """
        query = {"aggregate_id": aggregate_id, "version": {"$gte": from_version}}
        if aggregate_type:
            query["aggregate_type"] = aggregate_type

        events_cursor = self.collection.find(query).sort("version", 1)
        events = []

        async for event_doc in events_cursor:
            # Remove storage metadata
            event_dict = {k: v for k, v in event_doc.items() if not k.startswith('_')}
            events.append(DomainEvent(**event_dict))

        return events

    async def get_events_by_type(
        self,
        event_type: str,
        limit: int = 100,
        skip: int = 0
    ) -> List[DomainEvent]:
        """
        Get events by type

        Args:
            event_type: Event type to filter by
            limit: Maximum number of events
            skip: Number of events to skip

        Returns:
            List of domain events
        """
        events_cursor = self.collection.find({"event_type": event_type}).sort("timestamp", -1).skip(skip).limit(limit)
        events = []

        async for event_doc in events_cursor:
            event_dict = {k: v for k, v in event_doc.items() if not k.startswith('_')}
            events.append(DomainEvent(**event_dict))

        return events

    async def replay_events(
        self,
        aggregate_id: str,
        aggregate_type: str,
        event_handler: Callable[[DomainEvent], None],
        from_version: int = 1
    ) -> int:
        """
        Replay events for an aggregate to rebuild state

        Args:
            aggregate_id: Aggregate ID
            aggregate_type: Aggregate type
            event_handler: Function to handle each event
            from_version: Starting version

        Returns:
            Number of events replayed
        """
        events = await self.get_events_for_aggregate(aggregate_id, aggregate_type, from_version)
        replayed_count = 0

        for event in events:
            try:
                await event_handler(event)
                replayed_count += 1
            except Exception as e:
                logger.error(f"Event replay failed for event {event.event_id}: {e}")
                raise

        logger.info(f"Replayed {replayed_count} events for {aggregate_type}:{aggregate_id}")
        return replayed_count

    async def get_aggregate_version(self, aggregate_id: str, aggregate_type: str) -> int:
        """
        Get the current version of an aggregate

        Args:
            aggregate_id: Aggregate ID
            aggregate_type: Aggregate type

        Returns:
            Current version number
        """
        result = await self.collection.find_one(
            {"aggregate_id": aggregate_id, "aggregate_type": aggregate_type},
            sort=[("version", -1)]
        )

        return result["version"] if result else 0

class EventPublisher:
    """
    Publishes domain events to interested subscribers.
    Supports both synchronous and asynchronous event handling.
    """

    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to events of a specific type"""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)
        logger.info(f"Subscribed handler to event type: {event_type}")

    async def publish(self, event: DomainEvent):
        """
        Publish an event to all subscribers

        Args:
            event: Domain event to publish
        """
        if event.event_type in self.subscribers:
            tasks = []
            for handler in self.subscribers[event.event_type]:
                try:
                    if hasattr(handler, '__call__'):
                        # Assume async handler
                        tasks.append(handler(event))
                    else:
                        # Sync handler - run in thread pool
                        import asyncio
                        tasks.append(asyncio.to_thread(handler, event))
                except Exception as e:
                    logger.error(f"Event handler failed for {event.event_type}: {e}")

            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

        logger.debug(f"Published event: {event.event_type}")

# Global instances
event_store = None
event_publisher = EventPublisher()

# Domain events for GCN
class UserEvents:
    """User-related domain events"""

    @staticmethod
    def user_registered(user_id: str, email: str, sector: str) -> DomainEvent:
        return DomainEvent(
            event_id="",
            event_type="user.registered",
            aggregate_id=user_id,
            aggregate_type="user",
            event_data={
                "email": email,
                "sector": sector
            },
            metadata={"source": "auth_service"}
        )

    @staticmethod
    def user_profile_updated(user_id: str, changes: Dict[str, Any]) -> DomainEvent:
        return DomainEvent(
            event_id="",
            event_type="user.profile_updated",
            aggregate_id=user_id,
            aggregate_type="user",
            event_data={"changes": changes},
            metadata={"source": "profile_service"}
        )

    @staticmethod
    def user_deactivated(user_id: str, reason: str) -> DomainEvent:
        return DomainEvent(
            event_id="",
            event_type="user.deactivated",
            aggregate_id=user_id,
            aggregate_type="user",
            event_data={"reason": reason},
            metadata={"source": "admin_service"}
        )

class SolutionEvents:
    """Solution-related domain events"""

    @staticmethod
    def solution_created(solution_id: str, author_id: str, title: str) -> DomainEvent:
        return DomainEvent(
            event_id="",
            event_type="solution.created",
            aggregate_id=solution_id,
            aggregate_type="solution",
            event_data={
                "author_id": author_id,
                "title": title
            },
            metadata={"source": "solution_service"}
        )

    @staticmethod
    def solution_voted(solution_id: str, user_id: str, vote_value: int) -> DomainEvent:
        return DomainEvent(
            event_id="",
            event_type="solution.voted",
            aggregate_id=solution_id,
            aggregate_type="solution",
            event_data={
                "user_id": user_id,
                "vote_value": vote_value
            },
            metadata={"source": "solution_service"}
        )

class EventSourcingService:
    """
    High-level service for event sourcing operations
    """

    def __init__(self, event_store: EventStore):
        self.event_store = event_store

    async def publish_and_store(self, event: DomainEvent) -> str:
        """
        Store event and publish to subscribers

        Args:
            event: Domain event

        Returns:
            Event ID
        """
        # Store event
        event_id = await self.event_store.append_event(event)

        # Publish event
        await event_publisher.publish(event)

        return event_id

    async def rebuild_aggregate_state(
        self,
        aggregate_id: str,
        aggregate_type: str,
        initial_state: Any,
        event_reducer: Callable[[Any, DomainEvent], Any]
    ) -> Any:
        """
        Rebuild aggregate state from events

        Args:
            aggregate_id: Aggregate ID
            aggregate_type: Aggregate type
            initial_state: Initial state object
            event_reducer: Function to apply events to state

        Returns:
            Rebuilt state
        """
        events = await self.event_store.get_events_for_aggregate(aggregate_id, aggregate_type)

        current_state = initial_state
        for event in events:
            current_state = event_reducer(current_state, event)

        return current_state

# Event handlers for common operations
async def audit_user_events(event: DomainEvent):
    """Audit user events to database"""
    if event.aggregate_type == "user":
        # Store in audit collection
        audit_entry = {
            "user_id": event.aggregate_id,
            "action": event.event_type.replace("user.", ""),
            "details": event.event_data,
            "timestamp": event.timestamp,
            "event_id": event.event_id
        }

        from core.database import db
        await db.user_audit.insert_one(audit_entry)

async def update_search_index(event: DomainEvent):
    """Update search index when content changes"""
    try:
        from services.search_service import search_service
        if event.aggregate_type in ["solution", "event", "user"]:
            # Trigger reindexing
            await search_service.reindex_entity(event.aggregate_id, event.aggregate_type)
    except Exception as e:
        logger.error(f"Search index update failed: {e}")

async def send_notification_events(event: DomainEvent):
    """Send notifications based on events"""
    try:
        from core.notifications import create_notification

        if event.event_type == "solution.voted":
            # Notify solution author
            await create_notification(
                user_id=event.event_data["solution_author_id"],
                notif_type="solution_vote",
                title="Your solution received a vote",
                message=f"Your solution '{event.event_data['solution_title']}' received a vote"
            )
    except Exception as e:
        logger.error(f"Notification event handler failed: {e}")

# Setup event handlers
def setup_event_handlers():
    """Setup default event handlers"""
    event_publisher.subscribe("user.*", audit_user_events)
    event_publisher.subscribe("solution.*", update_search_index)
    event_publisher.subscribe("solution.*", send_notification_events)

# Initialize event sourcing
async def initialize_event_sourcing(db: AsyncIOMotorDatabase):
    """Initialize event sourcing system"""
    global event_store
    event_store = EventStore(db)

    # Setup handlers
    setup_event_handlers()

    logger.info("Event sourcing system initialized")

# Utility functions
async def record_event(
    event_type: str,
    aggregate_id: str,
    aggregate_type: str,
    event_data: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Record a domain event

    Args:
        event_type: Type of event
        aggregate_id: Aggregate ID
        aggregate_type: Aggregate type
        event_data: Event data
        metadata: Optional metadata

    Returns:
        Event ID
    """
    if event_store is None:
        logger.warning("Event store not initialized")
        return ""

    event = DomainEvent(
        event_id="",
        event_type=event_type,
        aggregate_id=aggregate_id,
        aggregate_type=aggregate_type,
        event_data=event_data,
        metadata=metadata or {},
        timestamp=""
    )

    return await event_store.append_event(event)