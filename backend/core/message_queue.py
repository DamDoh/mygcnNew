"""
Message Queue Integration for GCN
Provides async processing capabilities using Redis as message broker
"""
import json
import logging
import asyncio
import uuid
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass
from datetime import datetime, timezone
import aioredis

from core.cache import cache_manager

logger = logging.getLogger(__name__)

@dataclass
class QueueMessage:
    """Message structure for queue operations"""
    id: str
    queue_name: str
    payload: Dict[str, Any]
    priority: int = 0
    created_at: str = None
    retry_count: int = 0
    max_retries: int = 3
    delay_until: Optional[str] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now(timezone.utc).isoformat()

class MessageQueue:
    """
    Redis-based message queue for async processing.
    Supports priorities, retries, delayed messages, and dead letter queues.
    """

    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or "redis://localhost:6379"
        self.redis: Optional[aioredis.Redis] = None
        self.consumers: Dict[str, List[Callable]] = {}
        self.running = False

    async def initialize(self):
        """Initialize Redis connection"""
        try:
            self.redis = aioredis.from_url(self.redis_url)
            logger.info("Message queue initialized with Redis")
        except Exception as e:
            logger.error(f"Failed to initialize message queue: {e}")
            raise

    async def close(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()
            logger.info("Message queue connection closed")

    async def enqueue(
        self,
        queue_name: str,
        payload: Dict[str, Any],
        priority: int = 0,
        delay_seconds: int = 0,
        max_retries: int = 3
    ) -> str:
        """
        Add message to queue

        Args:
            queue_name: Name of the queue
            payload: Message payload
            priority: Message priority (higher = processed first)
            delay_seconds: Delay before message becomes available
            max_retries: Maximum retry attempts

        Returns:
            Message ID
        """
        message_id = str(uuid.uuid4())

        delay_until = None
        if delay_seconds > 0:
            delay_until = (datetime.now(timezone.utc).timestamp() + delay_seconds)

        message = QueueMessage(
            id=message_id,
            queue_name=queue_name,
            payload=payload,
            priority=priority,
            max_retries=max_retries,
            delay_until=str(delay_until) if delay_until else None
        )

        # Store message
        message_key = f"queue:message:{message_id}"
        await self.redis.set(message_key, json.dumps(message.__dict__))

        # Add to queue with priority
        queue_key = f"queue:{queue_name}"
        score = priority * -1  # Higher priority = lower score (processed first)

        if delay_until:
            # Add to delayed queue
            delayed_key = f"queue:delayed:{queue_name}"
            await self.redis.zadd(delayed_key, {message_id: delay_until})
        else:
            # Add to active queue
            await self.redis.zadd(queue_key, {message_id: score})

        logger.info(f"Enqueued message {message_id} to {queue_name}")
        return message_id

    async def dequeue(self, queue_name: str) -> Optional[QueueMessage]:
        """
        Get next message from queue

        Args:
            queue_name: Name of the queue

        Returns:
            QueueMessage or None if queue empty
        """
        queue_key = f"queue:{queue_name}"

        # Get highest priority message (lowest score)
        result = await self.redis.zpopmin(queue_key, count=1)

        if not result:
            return None

        message_id = result[0][0]
        message_key = f"queue:message:{message_id}"

        # Get message data
        message_data = await self.redis.get(message_key)
        if not message_data:
            logger.warning(f"Message {message_id} not found in storage")
            return None

        message_dict = json.loads(message_data)
        message = QueueMessage(**message_dict)

        # Mark as processing (add to processing set with TTL)
        processing_key = f"queue:processing:{queue_name}"
        await self.redis.sadd(processing_key, message_id)
        await self.redis.expire(processing_key, 300)  # 5 minute TTL

        logger.info(f"Dequeued message {message_id} from {queue_name}")
        return message

    async def acknowledge(self, queue_name: str, message_id: str):
        """
        Mark message as successfully processed

        Args:
            queue_name: Name of the queue
            message_id: Message ID to acknowledge
        """
        message_key = f"queue:message:{message_id}"
        processing_key = f"queue:processing:{queue_name}"

        # Remove from processing set
        await self.redis.srem(processing_key, message_id)

        # Delete message
        await self.redis.delete(message_key)

        logger.info(f"Acknowledged message {message_id} from {queue_name}")

    async def retry(self, queue_name: str, message: QueueMessage, delay_seconds: int = 60):
        """
        Retry a failed message

        Args:
            message: Message to retry
            delay_seconds: Delay before retry
        """
        message.retry_count += 1

        if message.retry_count >= message.max_retries:
            # Move to dead letter queue
            await self._move_to_dead_letter(queue_name, message)
            logger.warning(f"Message {message.id} moved to dead letter queue after {message.max_retries} retries")
            return

        # Update message
        message_key = f"queue:message:{message.id}"
        await self.redis.set(message_key, json.dumps(message.__dict__))

        # Re-queue with delay
        delayed_key = f"queue:delayed:{queue_name}"
        delay_until = datetime.now(timezone.utc).timestamp() + delay_seconds
        await self.redis.zadd(delayed_key, {message.id: delay_until})

        logger.info(f"Scheduled retry for message {message.id} in {delay_seconds}s")

    async def _move_to_dead_letter(self, queue_name: str, message: QueueMessage):
        """Move failed message to dead letter queue"""
        dlq_key = f"queue:dlq:{queue_name}"
        await self.redis.zadd(dlq_key, {message.id: datetime.now(timezone.utc).timestamp()})

        # Clean up processing state
        processing_key = f"queue:processing:{queue_name}"
        await self.redis.srem(processing_key, message.id)

    async def process_delayed_messages(self):
        """Move expired delayed messages to active queues"""
        for queue_name in await self._get_queue_names():
            delayed_key = f"queue:delayed:{queue_name}"
            active_key = f"queue:{queue_name}"

            now = datetime.now(timezone.utc).timestamp()

            # Get expired messages
            expired = await self.redis.zrangebyscore(delayed_key, 0, now, withscores=False)

            if expired:
                # Remove from delayed queue
                await self.redis.zrem(delayed_key, *expired)

                # Add to active queue (with default priority)
                for message_id in expired:
                    await self.redis.zadd(active_key, {message_id: 0})

                logger.info(f"Moved {len(expired)} delayed messages to {queue_name}")

    async def _get_queue_names(self) -> List[str]:
        """Get all queue names"""
        keys = await self.redis.keys("queue:*")
        queue_names = set()

        for key in keys:
            key_str = key.decode('utf-8') if isinstance(key, bytes) else key
            if key_str.startswith("queue:") and not any(key_str.startswith(f"queue:{prefix}") for prefix in ["message:", "processing:", "delayed:", "dlq:"]):
                queue_name = key_str[6:]  # Remove "queue:" prefix
                queue_names.add(queue_name)

        return list(queue_names)

    async def get_queue_stats(self, queue_name: str) -> Dict[str, Any]:
        """Get statistics for a queue"""
        active_key = f"queue:{queue_name}"
        delayed_key = f"queue:delayed:{queue_name}"
        processing_key = f"queue:processing:{queue_name}"
        dlq_key = f"queue:dlq:{queue_name}"

        stats = {
            "active": await self.redis.zcard(active_key),
            "delayed": await self.redis.zcard(delayed_key),
            "processing": await self.redis.scard(processing_key),
            "dead_letter": await self.redis.zcard(dlq_key)
        }

        return stats

# Global message queue instance
message_queue = MessageQueue()

# Worker management
class QueueWorker:
    """Background worker for processing queue messages"""

    def __init__(self, queue_name: str, handler: Callable[[QueueMessage], None]):
        self.queue_name = queue_name
        self.handler = handler
        self.running = False

    async def start(self):
        """Start the worker"""
        self.running = True
        logger.info(f"Starting queue worker for {self.queue_name}")

        while self.running:
            try:
                # Check for delayed messages
                await message_queue.process_delayed_messages()

                # Get next message
                message = await message_queue.dequeue(self.queue_name)

                if message:
                    try:
                        # Process message
                        await self.handler(message)
                        await message_queue.acknowledge(self.queue_name, message.id)

                    except Exception as e:
                        logger.error(f"Failed to process message {message.id}: {e}")
                        await message_queue.retry(self.queue_name, message)

                else:
                    # No messages, wait before checking again
                    await asyncio.sleep(1)

            except Exception as e:
                logger.error(f"Queue worker error: {e}")
                await asyncio.sleep(5)  # Back off on errors

    async def stop(self):
        """Stop the worker"""
        self.running = False
        logger.info(f"Stopped queue worker for {self.queue_name}")

# Common queue handlers
async def email_queue_handler(message: QueueMessage):
    """Handle email sending queue"""
    try:
        from core.email_service import send_email

        payload = message.payload
        await send_email(
            to_email=payload["to_email"],
            subject=payload["subject"],
            html_content=payload["html_content"]
        )

        logger.info(f"Email sent to {payload['to_email']}")

    except Exception as e:
        logger.error(f"Email queue handler error: {e}")
        raise

async def notification_queue_handler(message: QueueMessage):
    """Handle notification sending queue"""
    try:
        from core.notifications import create_notification

        payload = message.payload
        await create_notification(
            user_id=payload["user_id"],
            notif_type=payload["type"],
            title=payload["title"],
            message=payload["message"],
            link=payload.get("link")
        )

        logger.info(f"Notification sent to user {payload['user_id']}")

    except Exception as e:
        logger.error(f"Notification queue handler error: {e}")
        raise

async def data_processing_queue_handler(message: QueueMessage):
    """Handle data processing queue"""
    try:
        payload = message.payload
        operation = payload.get("operation")

        if operation == "user_deletion":
            from core.data_deletion_processor import process_user_deletion
            await process_user_deletion(payload["user_id"])

        elif operation == "data_export":
            from core.data_export_processor import process_data_export
            await process_data_export(payload["request_id"])

        elif operation == "bulk_notification":
            # Handle bulk notifications
            pass

        logger.info(f"Data processing completed: {operation}")

    except Exception as e:
        logger.error(f"Data processing queue handler error: {e}")
        raise

# Queue management functions
async def start_queue_workers():
    """Start all queue workers"""
    workers = [
        QueueWorker("email", email_queue_handler),
        QueueWorker("notification", notification_queue_handler),
        QueueWorker("data_processing", data_processing_queue_handler),
    ]

    tasks = []
    for worker in workers:
        task = asyncio.create_task(worker.start())
        tasks.append(task)

    logger.info(f"Started {len(workers)} queue workers")
    return tasks

async def stop_queue_workers(tasks: List[asyncio.Task]):
    """Stop all queue workers"""
    for task in tasks:
        task.cancel()

    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("Stopped all queue workers")

# Convenience functions for enqueuing common tasks
async def enqueue_email(to_email: str, subject: str, html_content: str, priority: int = 0):
    """Enqueue email for sending"""
    return await message_queue.enqueue(
        "email",
        {
            "to_email": to_email,
            "subject": subject,
            "html_content": html_content
        },
        priority=priority
    )

async def enqueue_notification(user_id: str, notif_type: str, title: str, message: str, link: str = None, priority: int = 0):
    """Enqueue notification for sending"""
    return await message_queue.enqueue(
        "notification",
        {
            "user_id": user_id,
            "type": notif_type,
            "title": title,
            "message": message,
            "link": link
        },
        priority=priority
    )

async def enqueue_data_processing(operation: str, **kwargs):
    """Enqueue data processing task"""
    return await message_queue.enqueue(
        "data_processing",
        {"operation": operation, **kwargs},
        priority=1  # Higher priority for data processing
    )