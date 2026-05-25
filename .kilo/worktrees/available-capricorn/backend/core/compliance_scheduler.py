"""
Compliance Reminder Scheduler
Sends periodic reminders to users about policy updates and compliance status
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from core.email_service import EmailService
from core.notifications import NotificationService

logger = logging.getLogger(__name__)


class ComplianceReminderScheduler:
    """Scheduler for compliance-related reminders and notifications"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.email_service = EmailService()
        self.notification_service = NotificationService()
        self.running = False
        self.check_interval = 3600  # Check every hour
    
    async def start(self):
        """Start the compliance reminder scheduler"""
        self.running = True
        logger.info("Compliance reminder scheduler started")
        asyncio.create_task(self._run_scheduler())
    
    async def stop(self):
        """Stop the scheduler"""
        self.running = False
        logger.info("Compliance reminder scheduler stopped")
    
    async def _run_scheduler(self):
        """Main scheduler loop"""
        while self.running:
            try:
                await self._process_pending_policy_notifications()
                await self._process_compliance_reminders()
                await self._process_mandatory_review_reminders()
            except Exception as e:
                logger.error(f"Compliance scheduler error: {e}")
            
            await asyncio.sleep(self.check_interval)
    
    async def _process_pending_policy_notifications(self):
        """Process and send notifications for pending policy updates"""
        # Find policies with upcoming effective dates
        now = datetime.now(timezone.utc)
        upcoming = now + timedelta(days=7)
        
        pending_docs = await self.db.compliance_documents.find({
            "effective_date": {"$lte": upcoming.isoformat(), "$gte": now.isoformat()},
            "is_active": True,
            "notify_users": True
        }).to_list(None)
        
        for doc in pending_docs:
            await self._notify_users_of_policy_update(doc)
    
    async def _notify_users_of_policy_update(self, document: dict):
        """Notify all users about a policy update"""
        # Get users who haven't accepted this version
        accepted_users = await self.db.user_consents.distinct(
            "user_id", 
            {"document_id": document["id"]}
        )
        
        users = await self.db.users.find({
            "id": {"$nin": accepted_users}
        }).to_list(None)
        
        channels = document.get("notification_channels", ["email", "in_app"])
        advance_days = document.get("advance_notice_days", 7)
        
        for user in users:
            await self._send_compliance_notification(
                user=user,
                document=document,
                notification_type="policy_update",
                channels=channels,
                advance_days=advance_days
            )
    
    async def _process_compliance_reminders(self):
        """Send periodic reminders to users with pending policies"""
        # Find users with pending policies but not reminded in last 7 days
        now = datetime.now(timezone.utc)
        seven_days_ago = (now - timedelta(days=7)).isoformat()
        
        pending_policies = await self._get_pending_policies_for_all_users()
        
        for user_id, policies in pending_policies.items():
            # Check last reminder sent
            last_reminder = await self.db.notifications.find_one({
                "user_id": user_id,
                "type": "compliance_reminder",
                "created_at": {"$gte": seven_days_ago}
            })
            
            if not last_reminder:
                user = await self.db.users.find_one({"id": user_id})
                if user:
                    await self._send_compliance_reminder(user, policies)
    
    async def _process_mandatory_review_reminders(self):
        """Send reminders for mandatory policy review after 90 days"""
        now = datetime.now(timezone.utc)
        ninety_days_ago = (now - timedelta(days=90)).isoformat()
        
        # Find consents that are about to expire (90 days old)
        old_consents = await self.db.user_consents.find({
            "accepted_at": {"$lte": ninety_days_ago}
        }).to_list(None)
        
        for consent in old_consents:
            # Check if user has accepted newer version
            newer_consent = await self.db.user_consents.find_one({
                "user_id": consent["user_id"],
                "document_id": consent["document_id"],
                "accepted_at": {"$gt": consent["accepted_at"]}
            })
            
            if not newer_consent:
                user = await self.db.users.find_one({"id": consent["user_id"]})
                if user:
                    await self._send_mandatory_review_reminder(user, consent)
    
    async def _get_pending_policies_for_all_users(self) -> dict:
        """Get all pending policies grouped by user"""
        result = {}
        
        # Get all active documents requiring acceptance
        docs = await self.db.compliance_documents.find({
            "is_active": True,
            "requires_acceptance": True
        }).to_list(None)
        
        for doc in docs:
            # Get users who haven't accepted
            accepted_users = await self.db.user_consents.distinct(
                "user_id",
                {"document_id": doc["id"]}
            )
            
            users = await self.db.users.find({
                "id": {"$nin": accepted_users}
            }).to_list(None)
            
            for user in users:
                if user["id"] not in result:
                    result[user["id"]] = []
                result[user["id"]].append(doc)
        
        return result
    
    async def _send_compliance_notification(
        self, 
        user: dict, 
        document: dict, 
        notification_type: str,
        channels: list,
        advance_days: int
    ):
        """Send a compliance notification to user"""
        notification = {
            "id": str(datetime.now(timezone.utc).timestamp() * 1000),
            "user_id": user["id"],
            "type": notification_type,
            "document_id": document["id"],
            "document_type": document["document_type"],
            "title": f"{document['title']} Updated",
            "message": f"Please review and accept the updated {document['title']} "
                       f"(v{document['version']}). Changes will take effect in "
                       f"{advance_days} days.",
            "channels": channels,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending"
        }
        
        await self.db.notifications.insert_one(notification)
        
        # Send in-app notification
        if "in_app" in channels:
            await self.notification_service.send_in_app(user["id"], notification)
        
        # Send email
        if "email" in channels and user.get("email"):
            await self.email_service.send_compliance_update_email(
                user_email=user["email"],
                user_name=user.get("full_name", "User"),
                document_title=document["title"],
                document_version=document["version"],
                changelog=document.get("changelog", ""),
                effective_date=document.get("effective_date")
            )
    
    async def _send_compliance_reminder(self, user: dict, policies: list):
        """Send a reminder about pending policies"""
        policy_names = [p["title"] for p in policies]
        
        notification = {
            "id": str(datetime.now(timezone.utc).timestamp() * 1000),
            "user_id": user["id"],
            "type": "compliance_reminder",
            "title": "Policy Acceptance Reminder",
            "message": f"Please review and accept the following policies: {', '.join(policy_names)}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending"
        }
        
        await self.db.notifications.insert_one(notification)
        
        if user.get("email"):
            await self.email_service.send_compliance_reminder_email(
                user_email=user["email"],
                user_name=user.get("full_name", "User"),
                policies=policy_names
            )
    
    async def _send_mandatory_review_reminder(self, user: dict, consent: dict):
        """Send a mandatory review reminder"""
        notification = {
            "id": str(datetime.now(timezone.utc).timestamp() * 1000),
            "user_id": user["id"],
            "type": "mandatory_review",
            "document_id": consent["document_id"],
            "title": "Mandatory Policy Review Required",
            "message": f"Please review and re-accept {consent['document_title']} "
                       f"(version {consent['accepted_version']}) for continued access.",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending"
        }
        
        await self.db.notifications.insert_one(notification)
        
        if user.get("email"):
            await self.email_service.send_mandatory_review_email(
                user_email=user["email"],
                user_name=user.get("full_name", "User"),
                document_title=consent["document_title"],
                version=consent["accepted_version"]
            )


# Global instance
compliance_scheduler = None


def start_compliance_scheduler(db):
    """Initialize and start the compliance scheduler"""
    global compliance_scheduler
    compliance_scheduler = ComplianceReminderScheduler(db)
    asyncio.create_task(compliance_scheduler.start())
    logger.info("Compliance scheduler initialized")


def stop_compliance_scheduler():
    """Stop the compliance scheduler"""
    global compliance_scheduler
    if compliance_scheduler:
        asyncio.create_task(compliance_scheduler.stop())