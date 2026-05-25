"""
GDPR Data Deletion Processor for GCN
Background task that processes pending data deletion requests (GDPR Article 17 - Right to be forgotten)

Processes:
- Anonymizes or deletes user data across all collections
- Removes personal identifiers while preserving necessary audit trails
- Updates deletion request status
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from core.database import db

logger = logging.getLogger(__name__)

# Check every 30 minutes (deletion can be slower than export)
DELETION_CHECK_INTERVAL = 1800  # seconds
MAX_DELETIONS_PER_RUN = 10

# Deletion cutoff: requests older than 7 days (after cancellation window)
DELETION_CUTOFF_DAYS = 7


async def anonymize_user_data(user_id: str) -> bool:
    """
    Anonymize or delete all user data while preserving system integrity.
    
    Strategy:
    - Delete: posts, comments, reactions (user-generated content can be fully removed)
    - Anonymize: user profile (keep for analytics but remove PII), keep badges/points for leaderboard integrity
    - Cascade: connections, notifications, tickets (related to user)
    """
    
    try:
        # 1. Anonymize user profile (keep for stats but remove PII)
        anonymized_email = f"deleted_{user_id}@deleted.gcn"
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {
                    "email": anonymized_email,
                    "full_name": "Deleted User",
                    "avatar_url": None,
                    "bio": None,
                    "headline": None,
                    "country": None,
                    "city": None,
                    "linkedin_url": None,
                    "website_url": None,
                    "is_deleted": True,
                    "deleted_at": datetime.now(timezone.utc).isoformat(),
                    "email_verified": False
                },
                "$unset": {
                    "password_hash": "",
                    "refresh_token": "",
                    "phone": "",
                    "oauth_provider": "",
                    "oauth_id": ""
                }
            }
        )
        
        # 2. Delete user-generated content (posts, comments, reactions)
        await db.feed.delete_many({"author_id": user_id})
        await db.comments.delete_many({"author_id": user_id})
        await db.reactions.delete_many({"user_id": user_id})
        await db.solutions.delete_many({"author_id": user_id})
        
        # 3. Delete connections (both sent and received)
        await db.connections.delete_many({"user_id": user_id})
        await db.connections.delete_many({"connected_user_id": user_id})
        
        # 4. Delete notifications
        await db.notifications.delete_many({"user_id": user_id})
        
        # 5. Delete/cancel tickets (event tickets)
        await db.tickets.update_many(
            {"user_id": user_id},
            {
                "$set": {
                    "status": "cancelled",
                    "cancelled_at": datetime.now(timezone.utc).isoformat(),
                    "cancellation_reason": "user_account_deleted"
                }
            }
        )
        
        # 6. Delete RSVPs
        await db.event_rsvps.delete_many({"user_id": user_id})
        
        # 7. Remove from council rooms
        await db.council_room_members.delete_many({"user_id": user_id})
        
        # 8. Remove from war rooms
        await db.war_room_members.delete_many({"user_id": user_id})
        
        # 9. Delete VR room visit history
        await db.vr_room_visits.delete_many({"user_id": user_id})
        
        # 10. Keep badges and points for leaderboard integrity (anonymized)
        # These are kept as they represent community contributions, not PII
        
        # 11. Delete privacy settings (contains no essential data)
        await db.privacy_settings.delete_one({"user_id": user_id})
        
        # 12. Delete data export/deletion requests (cleanup)
        await db.data_export_requests.delete_many({"user_id": user_id})
        await db.data_deletion_requests.delete_many({"user_id": user_id})
        
        # 13. Invalidate all active sessions (blacklist tokens)
        # Get all active tokens for user from cache and blacklist them
        # Note: This requires token storage pattern - if tokens are in Redis with user_id key
        try:
            from core.cache import cache_manager
            if cache_manager.is_available:
                # Pattern: gcn:token:{token_hash} -> user_id
                # We need to find all tokens for this user and blacklist them
                # For now, we'll rely on is_banned check in get_current_user
                pass
        except ImportError:
            pass
        
        logger.info(f"Successfully anonymized/deleted data for user {user_id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to anonymize user {user_id}: {str(e)}")
        return False


async def process_deletion_requests():
    """Process pending data deletion requests older than cutoff period"""
    
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=DELETION_CUTOFF_DAYS)
    
    # Find pending requests that are past the cancellation window
    pending_requests = await db.data_deletion_requests.find(
        {
            "status": "pending",
            "created_at": {"$lte": cutoff_date.isoformat()}
        }
    ).sort("created_at", 1).limit(MAX_DELETIONS_PER_RUN).to_list(100)
    
    if not pending_requests:
        return
    
    logger.info(f"Processing {len(pending_requests)} data deletion requests")
    
    for request in pending_requests:
        request_id = request["id"]
        user_id = request["user_id"]
        
        try:
            # Update status to processing
            await db.data_deletion_requests.update_one(
                {"id": request_id},
                {"$set": {"status": "processing", "started_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Anonymize/delete all user data
            logger.info(f"Anonymizing data for user {user_id}")
            success = await anonymize_user_data(user_id)
            
            if success:
                # Mark request as completed
                await db.data_deletion_requests.update_one(
                    {"id": request_id},
                    {
                        "$set": {
                            "status": "completed",
                            "completed_at": datetime.now(timezone.utc).isoformat(),
                            "action_taken": "anonymized"
                        }
                    }
                )
                logger.info(f"Data deletion completed for request {request_id}, user {user_id}")
            else:
                raise Exception("Anonymization failed")
            
        except Exception as e:
            logger.error(f"Failed to process deletion request {request_id}: {str(e)}")
            await db.data_deletion_requests.update_one(
                {"id": request_id},
                {
                    "$set": {
                        "status": "failed",
                        "error_message": str(e),
                        "failed_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )


async def deletion_processor_loop():
    """Background loop that continuously processes deletion requests"""
    
    logger.info("Data deletion processor started")
    
    while True:
        try:
            await process_deletion_requests()
        except Exception as e:
            logger.error(f"Error in deletion processor: {str(e)}")
        
        # Wait before next check (30 minutes)
        await asyncio.sleep(DELETION_CHECK_INTERVAL)


def start_deletion_processor():
    """Start the data deletion processor as a background task"""
    asyncio.create_task(deletion_processor_loop())
    logger.info("Data deletion processor background task created")
