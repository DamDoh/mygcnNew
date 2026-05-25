"""
Digest Notification Service for GCN
Bundles multiple notifications into scheduled digests (daily, weekly, monthly)
"""

import asyncio
import logging
from core.intelligent_push_scheduler import NotificationPriority
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class DigestNotificationService:
    """
    Service for creating and sending digest notifications
    Bundles multiple updates into consolidated notifications
    """
    
    def __init__(self, db, push_scheduler):
        self.db = db
        self.push_scheduler = push_scheduler
        
        # Digest templates
        self.DIGEST_TEMPLATES = {
            "daily": {
                "title": "Your Daily Digest",
                "subject": "Your GCN Daily Digest - {date}",
                "description": "Here's what happened today"
            },
            "weekly": {
                "title": "Weekly Summary",
                "subject": "Your GCN Weekly Summary - {date}",
                "description": "Here's what happened this week"
            },
            "monthly": {
                "title": "Monthly Recap",
                "subject": "Your GCN Monthly Recap - {date}",
                "description": "Here's what happened this month"
            }
        }
        
        # Grouping by type for digest organization
        self.DIGEST_CATEGORIES = {
            "messages": ["message_received", "reply", "mention"],
            "reactions": ["message_reaction", "post_reaction", "post_comment"],
            "connections": ["connection_request", "connection_accepted"],
            "events": ["event_rsvp", "event_reminder", "cohost_added", "event_updated", "event_cancelled"],
            "solutions": ["solution_vote"],
            "account": ["tier_upgrade"]
        }
    
    async def process_digests(self, frequency: str):
        """
        Process and send digest notifications for a given frequency
        
        Args:
            frequency: "daily", "weekly", or "monthly"
        """
        try:
            logger.info(f"Processing {frequency} digests...")
            
            # Get all users with this digest frequency
            users = await self._get_users_with_digest_frequency(frequency)
            
            # Group digest items by user
            user_items = await self._get_digest_items_for_users(users, frequency)
            
            # Process each user's digest
            sent_count = 0
            for user_id, items in user_items.items():
                try:
                    success = await self._send_digest(user_id, items, frequency)
                    if success:
                        sent_count += 1
                        # Mark items as sent
                        item_ids = [item["_id"] for item in items]
                        await self.db.digest_items.update_many(
                            {"_id": {"$in": item_ids}},
                            {"$set": {"digest_sent": True, "digest_sent_at": datetime.now(timezone.utc).isoformat()}}
                        )
                except Exception as e:
                    logger.error(f"Error sending digest to user {user_id}: {e}")
            
            logger.info(f"Sent {sent_count}/{len(users)} {frequency} digests")
            
        except Exception as e:
            logger.error(f"Error processing {frequency} digests: {e}")
    
    async def _get_users_with_digest_frequency(self, frequency: str) -> List[str]:
        """Get all user IDs with the specified digest frequency"""
        try:
            prefs = await self.db.notification_preferences.find(
                {
                    "digest_enabled": True,
                    "digest_frequency": frequency,
                    "push_enabled": True
                },
                {"user_id": 1}
            ).to_list(10000)
            
            return [p["user_id"] for p in prefs]
        except Exception as e:
            logger.error(f"Error getting users for {frequency} digest: {e}")
            return []
    
    async def _get_digest_items_for_users(self, user_ids: List[str], frequency: str) -> Dict[str, List[Dict]]:
        """Get digest items grouped by user"""
        user_items = defaultdict(list)
        
        if not user_ids:
            return user_items
        
        try:
            # Determine time window based on frequency
            if frequency == "daily":
                cutoff = datetime.now(timezone.utc) - timedelta(days=1)
            elif frequency == "weekly":
                cutoff = datetime.now(timezone.utc) - timedelta(weeks=1)
            elif frequency == "monthly":
                cutoff = datetime.now(timezone.utc) - timedelta(days=30)
            else:
                cutoff = datetime.now(timezone.utc) - timedelta(days=1)
            
            # Get items not yet sent
            items = await self.db.digest_items.find({
                "user_id": {"$in": user_ids},
                "digest_frequency": frequency,
                "digest_sent": {"$ne": True},
                "created_at": {"$gte": cutoff.isoformat()}
            }).sort("created_at", 1).to_list(10000)
            
            # Group by user
            for item in items:
                user_items[item["user_id"]].append(item)
            
            return user_items
            
        except Exception as e:
            logger.error(f"Error getting digest items: {e}")
            return user_items
    
    async def _send_digest(self, user_id: str, items: List[Dict], frequency: str) -> bool:
        """Send a digest notification to a user"""
        try:
            if not items:
                return False
            
            # Get user profile
            user = await self.db.users.find_one({"id": user_id}, {"_id": 0})
            if not user:
                return False
            
            # Categorize items
            categorized = self._categorize_items(items)
            
            # Build digest message
            template = self.DIGEST_TEMPLATES[frequency]
            
            # Count total items
            total_count = len(items)
            
            # Build rich notification text
            lines = []
            lines.append(f"{template['title']}: {total_count} updates")
            
            # Add highlights from each category
            for category, category_items in categorized.items():
                if category_items:
                    cat_name = category.capitalize()
                    count = len(category_items)
                    lines.append(f"• {cat_name}: {count} new")
            
            body = "\n".join(lines)
            
            # Send push notification
            success = await self.push_scheduler._send_push_now(
                user_id=user_id,
                title=template["title"],
                body=body,
                priority=NotificationPriority.LOW,
                data={
                    "digest": True,
                    "frequency": frequency,
                    "item_count": total_count,
                    "categories": {k: len(v) for k, v in categorized.items()}
                },
                icon=None,
                badge=None,
                actions=None,
                tag=f"digest-{frequency}",
                require_interaction=False,
                renotify=False,
                silent=False,
                content_available=False,
                expiry=None,
                thread_id=f"digest-{frequency}-{user_id}",
                collapse_key=f"digest-{frequency}"
            )
            
            if success:
                logger.info(f"Sent {frequency} digest to user {user_id} with {total_count} items")
            else:
                logger.warning(f"Failed to send {frequency} digest to user {user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error in _send_digest for user {user_id}: {e}")
            return False
    
    def _categorize_items(self, items: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize digest items by type"""
        categorized = defaultdict(list)
        
        for item in items:
            ntype = item.get("type", "other")
            
            # Find category
            found_category = False
            for category, types in self.DIGEST_CATEGORIES.items():
                if ntype in types:
                    categorized[category].append(item)
                    found_category = True
                    break
            
            if not found_category:
                categorized["other"].append(item)
        
        return dict(categorized)
    
    async def get_digest_preview(self, user_id: str, frequency: str) -> Dict[str, Any]:
        """Get preview of upcoming digest for a user (for UI)"""
        try:
            # Get items that would be in next digest
            if frequency == "daily":
                cutoff = datetime.now(timezone.utc) - timedelta(days=1)
            elif frequency == "weekly":
                cutoff = datetime.now(timezone.utc) - timedelta(weeks=1)
            elif frequency == "monthly":
                cutoff = datetime.now(timezone.utc) - timedelta(days=30)
            
            items = await self.db.digest_items.find({
                "user_id": user_id,
                "digest_frequency": frequency,
                "digest_sent": {"$ne": True}
            }).to_list(100)
            
            categorized = self._categorize_items(items)
            
            return {
                "frequency": frequency,
                "total_items": len(items),
                "categories": {k: len(v) for k, v in categorized.items()},
                "items": items[:10]  # Preview first 10
            }
            
        except Exception as e:
            logger.error(f"Error getting digest preview: {e}")
            return {"error": str(e)}


# Global instance
digest_service = None


async def initialize_digest_service(db, push_scheduler):
    """Initialize the digest service"""
    global digest_service
    digest_service = DigestNotificationService(db, push_scheduler)
    return digest_service


def start_digest_scheduler():
    """Start the digest scheduler background tasks"""
    asyncio.create_task(digest_scheduler_loop())
    logger.info("Digest scheduler background task created")


async def digest_scheduler_loop():
    """Background loop that processes digests at appropriate times"""
    logger.info("Digest scheduler started")
    
    # Wait before starting
    await asyncio.sleep(30)
    
    while True:
        try:
            now = datetime.now(timezone.utc)
            
            # Daily digest at 9 AM local time (we'll approximate with UTC)
            # In production, would schedule per user's timezone
            if now.hour == 9 and now.minute < 5:  # Run once around 9 AM
                await digest_service.process_digests("daily")
            
            # Weekly digest on Monday at 9 AM
            if now.weekday() == 0 and now.hour == 9 and now.minute < 5:
                await digest_service.process_digests("weekly")
            
            # Monthly digest on 1st of month at 9 AM
            if now.day == 1 and now.hour == 9 and now.minute < 5:
                await digest_service.process_digests("monthly")
            
            # Check every 5 minutes
            await asyncio.sleep(300)
            
        except Exception as e:
            logger.error(f"Error in digest scheduler: {e}")
            await asyncio.sleep(300)
