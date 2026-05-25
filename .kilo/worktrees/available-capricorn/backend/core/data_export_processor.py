"""
GDPR Data Export Processor for GCN
Background task that processes pending data export requests (GDPR Article 15/20)

Processes:
- Collects all user data from multiple collections
- Creates a ZIP archive with JSON exports
- Uploads to S3 and sends download link via email
- Updates request status in database
"""
import asyncio
import logging
import json
import zipfile
import io
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any

from core.database import db
from core.email_service import send_data_export_email
from core.storage import upload_file_to_s3

logger = logging.getLogger(__name__)

# Check every 10 minutes
EXPORT_CHECK_INTERVAL = 600  # seconds
MAX_EXPORTS_PER_RUN = 10

# GDPR compliance: 30-day deadline for data export requests
GDPR_EXPORT_DEADLINE_DAYS = 30


async def collect_user_data(user_id: str) -> Dict[str, Any]:
    """Collect all user data from all collections"""
    
    data = {
        "user_id": user_id,
        "export_generated_at": datetime.now(timezone.utc).isoformat(),
        "collections": {}
    }
    
    # User profile
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if user:
        data["collections"]["user"] = user
    
    # Feed posts
    posts = await db.feed.find({"author_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["feed_posts"] = posts
    
    # Solutions
    solutions = await db.solutions.find({"author_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["solutions"] = solutions
    
    # Comments
    comments = await db.comments.find({"author_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["comments"] = comments
    
    # Reactions
    reactions = await db.reactions.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["reactions"] = reactions
    
    # Connections (sent and received)
    sent_requests = await db.connections.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    received_requests = await db.connections.find({"connected_user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["connections_sent"] = sent_requests
    data["collections"]["connections_received"] = received_requests
    
    # Notifications
    notifications = await db.notifications.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["notifications"] = notifications
    
    # Events attended
    tickets = await db.tickets.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["tickets"] = tickets
    
    # Event RSVPs
    rsvps = await db.event_rsvps.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["event_rsvps"] = rsvps
    
    # Council room participation
    room_memberships = await db.council_room_members.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["council_room_memberships"] = room_memberships
    
    # VR room visits
    vr_visits = await db.vr_room_visits.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["vr_room_visits"] = vr_visits
    
    # War room participation
    war_memberships = await db.war_room_members.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["war_room_memberships"] = war_memberships
    
    # Badges
    badges = await db.user_badges.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["badges"] = badges
    
    # Gamification points history
    points_history = await db.points_history.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["points_history"] = points_history
    
    # Privacy settings
    privacy = await db.privacy_settings.find_one({"user_id": user_id}, {"_id": 0})
    if privacy:
        data["collections"]["privacy_settings"] = privacy
    
    # Security events (login history)
    security_events = await db.security_events.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("created_at", -1).limit(100).to_list(100)
    data["collections"]["security_events"] = security_events
    
    # Mentions received
    mentions = await db.mentions.find({"mentioned_user_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["mentions"] = mentions
    
    # Digest subscriptions and history
    digest_subscriptions = await db.digest_subscriptions.find({"user_id": user_id}, {"_id": 0}).to_list(100)
    data["collections"]["digest_subscriptions"] = digest_subscriptions
    
    # Impact reports (created or assigned)
    impact_reports_created = await db.impact_reports.find({"author_id": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["impact_reports_created"] = impact_reports_created
    impact_reports_assigned = await db.impact_reports.find({"assigned_to": user_id}, {"_id": 0}).to_list(1000)
    data["collections"]["impact_reports_assigned"] = impact_reports_assigned
    
    return data


async def create_zip_archive(user_data: Dict[str, Any]) -> bytes:
    """Create a ZIP file containing JSON exports of user data"""
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add main JSON file with all data
        json_data = json.dumps(user_data, indent=2, default=str)
        zip_file.writestr("gcn_export.json", json_data)
        
        # Add individual collection files for easier reading
        for collection_name, collection_data in user_data["collections"].items():
            collection_json = json.dumps(collection_data, indent=2, default=str)
            zip_file.writestr(f"collections/{collection_name}.json", collection_json)
        
        # Add README
        readme = f"""GCN Data Export
Generated: {user_data['export_generated_at']}
User ID: {user_data['user_id']}

This export contains all personal data stored in the Global Council of Nations platform
in accordance with GDPR Article 15 (Right of Access) and Article 20 (Right to Data Portability).

Collections included:
- user: Profile information
- feed_posts: All posts created
- solutions: All solutions posted
- comments: All comments made
- reactions: All reactions (likes, etc.)
- connections_sent: Connection requests sent
- connections_received: Connection requests received
- notifications: All notifications received
- tickets: Event tickets purchased
- event_rsvps: Event RSVPs
- council_room_memberships: Council room participation
- vr_room_visits: VR room visits
- war_room_memberships: War room participation
- badges: Badges earned
- points_history: Gamification points history
- privacy_settings: Privacy preferences
- security_events: Login and security events

For data deletion requests, please contact support@gcn.org.
"""
        zip_file.writestr("README.txt", readme)
    
    zip_buffer.seek(0)
    return zip_buffer.getvalue()


async def process_export_requests():
    """
    Process pending data export requests.
    
    GDPR Compliance:
    - Processes up to MAX_EXPORTS_PER_RUN requests per cycle
    - Checks for requests approaching 30-day deadline
    - Logs alerts for overdue exports
    """
    
    # Find pending requests (limit to avoid overwhelming system)
    pending_requests = await db.data_export_requests.find(
        {"status": "pending"}
    ).sort("created_at", 1).limit(MAX_EXPORTS_PER_RUN).to_list(100)
    
    if not pending_requests:
        return
    
    logger.info(f"Processing {len(pending_requests)} data export requests")
    
    now = datetime.now(timezone.utc)
    
    for request in pending_requests:
        request_id = request["id"]
        user_id = request["user_id"]
        created_at = request.get("created_at")
        
        # Check GDPR deadline compliance
        if created_at:
            # Parse created_at if it's a string
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                except (ValueError, TypeError):
                    # Invalid date format - use current time as fallback
                    created_at = now
            
            days_pending = (now - created_at).days
            days_remaining = GDPR_EXPORT_DEADLINE_DAYS - days_pending
            
            # Alert if approaching or past deadline
            if days_remaining <= 0:
                logger.error(f"GDPR DEADLINE EXCEEDED: Export request {request_id} is {abs(days_remaining)} days overdue!")
                # Mark as urgent
                await db.data_export_requests.update_one(
                    {"id": request_id},
                    {"$set": {"priority": "urgent", "deadline_exceeded": True}}
                )
            elif days_remaining <= 5:
                logger.warning(f"GDPR deadline approaching: Export request {request_id} has {days_remaining} days remaining")
        
        try:
            # Update status to processing
            await db.data_export_requests.update_one(
                {"id": request_id},
                {"$set": {"status": "processing", "started_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Collect all user data
            logger.info(f"Collecting data for user {user_id}")
            user_data = await collect_user_data(user_id)
            
            # Create ZIP archive
            logger.info(f"Creating ZIP archive for request {request_id}")
            zip_bytes = await create_zip_archive(user_data)
            
            # Upload to S3
            logger.info(f"Uploading to S3 for request {request_id}")
            s3_key = f"data-exports/{user_id}/{request_id}.zip"
            s3_url = await upload_file_to_s3(
                file_data=zip_bytes,
                key=s3_key,
                content_type="application/zip"
            )
            
            # Update request as completed
            await db.data_export_requests.update_one(
                {"id": request_id},
                {
                    "$set": {
                        "status": "completed",
                        "download_url": s3_url,
                        "completed_at": datetime.now(timezone.utc).isoformat(),
                        "file_size_bytes": len(zip_bytes)
                    }
                }
            )
            
            # Send email notification
            user_email = user.get("email")  # Need to fetch user email
            user_record = await db.users.find_one({"id": user_id}, {"email": 1})
            if user_record:
                await send_data_export_email(
                    to_email=user_record["email"],
                    user_id=user_id,
                    download_url=s3_url,
                    expires_days=7
                )
            
            logger.info(f"Data export completed for request {request_id}, user {user_id}")
            
        except Exception as e:
            logger.error(f"Failed to process export request {request_id}: {str(e)}")
            await db.data_export_requests.update_one(
                {"id": request_id},
                {
                    "$set": {
                        "status": "failed",
                        "error_message": str(e),
                        "failed_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )


async def export_processor_loop():
    """Background loop that continuously processes export requests"""
    
    logger.info("Data export processor started")
    
    while True:
        try:
            await process_export_requests()
        except Exception as e:
            logger.error(f"Error in export processor: {str(e)}")
        
        # Wait before next check
        await asyncio.sleep(EXPORT_CHECK_INTERVAL)


def start_export_processor():
    """Start the data export processor as a background task"""
    asyncio.create_task(export_processor_loop())
    logger.info("Data export processor background task created")
