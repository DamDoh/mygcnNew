"""
Database Transaction Utilities for GCN
Provides transactional operations for MongoDB
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Callable, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClientSession
from core.database import db

logger = logging.getLogger(__name__)

async def with_transaction(func: Callable[..., Any], *args, **kwargs) -> Any:
    """
    Execute a function within a MongoDB transaction.

    Args:
        func: Async function to execute within transaction
        *args: Arguments to pass to func
        **kwargs: Keyword arguments to pass to func

    Returns:
        Result of the function

    Raises:
        Exception: If transaction fails or func raises an exception
    """
    session: Optional[AsyncIOMotorClientSession] = None

    try:
        # Start transaction
        async with await db.client.start_session() as session:
            async with session.start_transaction():
                logger.debug("Started database transaction")

                # Execute function within transaction
                result = await func(session, *args, **kwargs)

                # Commit transaction (automatic on context exit if successful)
                logger.debug("Database transaction committed successfully")
                return result

    except Exception as e:
        logger.error(f"Database transaction failed: {e}")
        raise

async def execute_transactional_operation(
    operation_name: str,
    operation_func: Callable[[AsyncIOMotorClientSession], Any],
    *args,
    **kwargs
) -> Any:
    """
    Wrapper for transactional operations with logging.

    Args:
        operation_name: Name of the operation for logging
        operation_func: Function to execute within transaction
        *args: Additional args for operation_func
        **kwargs: Additional kwargs for operation_func

    Returns:
        Result of the operation
    """
    logger.info(f"Starting transactional operation: {operation_name}")

    try:
        result = await with_transaction(operation_func, *args, **kwargs)
        logger.info(f"Transactional operation completed: {operation_name}")
        return result
    except Exception as e:
        logger.error(f"Transactional operation failed: {operation_name} - {e}")
        raise

# Specific transactional operations for common use cases

async def transactional_user_deletion(session: AsyncIOMotorClientSession, user_id: str) -> bool:
    """
    Transactional user account deletion.
    Ensures all user data is removed atomically.
    """
    try:
        # Delete user record
        await session.client[db.name].users.delete_one({"id": user_id}, session=session)

        # Delete related data
        collections_to_clean = [
            ("feed_posts", {"author_id": user_id}),
            ("comments", {"author_id": user_id}),
            ("reactions", {"user_id": user_id}),
            ("solutions", {"author_id": user_id}),
            ("connections", {"$or": [{"requester_id": user_id}, {"target_id": user_id}]}),
            ("notifications", {"user_id": user_id}),
            ("messages", {"$or": [{"sender_id": user_id}, {"recipient_id": user_id}]}),
            ("event_rsvps", {"user_id": user_id}),
            ("council_room_members", {"user_id": user_id}),
            ("war_room_members", {"user_id": user_id}),
            ("vr_room_visits", {"user_id": user_id}),
            ("data_export_requests", {"user_id": user_id}),
            ("data_deletion_requests", {"user_id": user_id}),
            ("privacy_settings", {"user_id": user_id}),
            ("notification_preferences", {"user_id": user_id}),
            ("digest_subscriptions", {"user_id": user_id}),
            ("two_factor_backup_codes", {"user_id": user_id}),
            ("passkeys", {"user_id": user_id})
        ]

        for collection_name, query in collections_to_clean:
            await session.client[db.name][collection_name].delete_many(query, session=session)

        # Update tickets (don't delete, just anonymize)
        await session.client[db.name].tickets.update_many(
            {"user_id": user_id},
            {"$set": {"user_id": "deleted", "user_name": "Deleted User"}},
            session=session
        )

        logger.info(f"Successfully deleted user {user_id} and all associated data")
        return True

    except Exception as e:
        logger.error(f"Failed to delete user {user_id}: {e}")
        raise

async def transactional_event_creation(session: AsyncIOMotorClientSession, event_data: dict) -> str:
    """
    Transactional event creation with validation.
    """
    try:
        # Insert event
        result = await session.client[db.name].events.insert_one(event_data, session=session)
        event_id = str(result.inserted_id)

        # Create initial analytics record
        analytics_data = {
            "event_id": event_id,
            "total_views": 0,
            "unique_views": 0,
            "total_rsvps": 0,
            "confirmed_attendees": 0,
            "no_shows": 0,
            "feedback_ratings": [],
            "average_rating": 0,
            "created_at": event_data.get("created_at"),
            "updated_at": event_data.get("created_at")
        }

        await session.client[db.name].event_analytics.insert_one(analytics_data, session=session)

        logger.info(f"Successfully created event {event_id} with analytics")
        return event_id

    except Exception as e:
        logger.error(f"Failed to create event: {e}")
        raise

async def transactional_solution_vote(session: AsyncIOMotorClientSession, solution_id: str, user_id: str, vote_value: int) -> dict:
    """
    Transactional solution voting to prevent race conditions.
    """
    try:
        # Check if user already voted
        existing_vote = await session.client[db.name].solution_votes.find_one(
            {"solution_id": solution_id, "user_id": user_id},
            session=session
        )

        solution_collection = session.client[db.name].solutions

        if existing_vote:
            old_value = existing_vote["value"]

            if old_value == vote_value:
                # Remove vote
                await session.client[db.name].solution_votes.delete_one(
                    {"solution_id": solution_id, "user_id": user_id},
                    session=session
                )

                # Update solution vote count
                await solution_collection.update_one(
                    {"id": solution_id},
                    {"$inc": {"vote_count": -old_value}},
                    session=session
                )

                return {"action": "removed", "old_value": old_value}
            else:
                # Change vote
                await session.client[db.name].solution_votes.update_one(
                    {"solution_id": solution_id, "user_id": user_id},
                    {"$set": {"value": vote_value, "updated_at": datetime.now(timezone.utc).isoformat()}},
                    session=session
                )

                # Update solution vote count
                vote_diff = vote_value - old_value
                await solution_collection.update_one(
                    {"id": solution_id},
                    {"$inc": {"vote_count": vote_diff}},
                    session=session
                )

                return {"action": "changed", "old_value": old_value, "new_value": vote_value}
        else:
            # New vote
            vote_doc = {
                "id": str(uuid.uuid4()),
                "solution_id": solution_id,
                "user_id": user_id,
                "value": vote_value,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }

            await session.client[db.name].solution_votes.insert_one(vote_doc, session=session)

            # Update solution vote count
            await solution_collection.update_one(
                {"id": solution_id},
                {"$inc": {"vote_count": vote_value}},
                session=session
            )

            return {"action": "added", "value": vote_value}

    except Exception as e:
        logger.error(f"Failed to process solution vote: {e}")
        raise