"""
GCN Database Index Management
MongoDB index definitions for optimal query performance at scale
"""
import logging
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


async def create_indexes(db: AsyncIOMotorDatabase):
    """
    Create all necessary indexes for GCN collections.
    Should be called on application startup.
    """
    logger.info("Creating MongoDB indexes...")
    
    try:
        # ============== USERS COLLECTION ==============
        await db.users.create_index("id", unique=True)
        # Email must be unique only when present (allow phone-only and partial-OAuth users with null email)
        # Drop legacy non-partial unique index if it exists, then recreate with partial filter
        try:
            existing = await db.users.index_information()
            email_idx = existing.get("email_1")
            if email_idx is not None and "partialFilterExpression" not in email_idx:
                await db.users.drop_index("email_1")
                logger.info("  - dropped legacy non-partial users.email_1 index")
        except Exception as _e:
            logger.warning(f"  - could not inspect/drop legacy email index: {_e}")
        await db.users.create_index(
            "email",
            unique=True,
            partialFilterExpression={"email": {"$type": "string"}},
            name="email_1",
        )
        # Phone must be unique only when present (allow email-only users with null phone)
        try:
            existing = await db.users.index_information()
            phone_idx = existing.get("phone_1")
            if phone_idx is not None and "partialFilterExpression" not in phone_idx:
                await db.users.drop_index("phone_1")
                logger.info("  - dropped legacy non-partial users.phone_1 index")
        except Exception as _e:
            logger.warning(f"  - could not inspect/drop legacy phone index: {_e}")
        await db.users.create_index(
            "phone",
            unique=True,
            partialFilterExpression={"phone": {"$type": "string"}},
            name="phone_1",
        )
        await db.users.create_index([("sector", 1)])
        await db.users.create_index([("trust_score", -1)])  # For trust score queries
        await db.users.create_index([("is_admin", 1)])
        await db.users.create_index([("created_at", -1)])
        # Compound index for search
        await db.users.create_index([
            ("full_name", "text"),
            ("headline", "text"),
            ("bio", "text")
        ], name="users_text_search")
        # Compound index for leaderboard queries (sector + trust_score)
        await db.users.create_index([("sector", 1), ("trust_score", -1)], name="sector_trust_leaderboard")
        logger.info("  - users indexes created")
        
        # ============== CONNECTIONS COLLECTION ==============
        await db.connections.create_index("id", unique=True)
        # Modern schema fields (requester_id / target_id)
        await db.connections.create_index("requester_id")
        await db.connections.create_index("target_id")
        await db.connections.create_index("status")
        await db.connections.create_index("created_at")

        # Compound unique index on the *real* schema. Dedup pre-existing
        # duplicates first, keeping the oldest row per (requester_id, target_id) pair.
        try:
            pipeline = [
                {"$match": {"requester_id": {"$ne": None}, "target_id": {"$ne": None}}},
                {"$group": {
                    "_id": {"r": "$requester_id", "t": "$target_id"},
                    "count": {"$sum": 1},
                    "ids": {"$push": "$_id"},
                }},
                {"$match": {"count": {"$gt": 1}}},
            ]
            dupes = await db.connections.aggregate(pipeline).to_list(length=None)
            for dup in dupes:
                ids_to_remove = dup["ids"][1:]
                if ids_to_remove:
                    await db.connections.delete_many({"_id": {"$in": ids_to_remove}})
                    logger.info(
                        f"  - connections: removed {len(ids_to_remove)} duplicate rows for "
                        f"(requester_id={dup['_id']['r']}, target_id={dup['_id']['t']})"
                    )

            # Drop legacy/broken index if present, then build the correct unique compound.
            for legacy in ("from_user_1_to_user_1", "from_user_1", "to_user_1", "to_user_1_status_1"):
                try:
                    await db.connections.drop_index(legacy)
                    logger.info(f"  - connections: dropped legacy index {legacy}")
                except Exception:
                    pass

            await db.connections.create_index(
                [("requester_id", 1), ("target_id", 1)],
                unique=True,
                partialFilterExpression={
                    "requester_id": {"$type": "string"},
                    "target_id": {"$type": "string"},
                },
                name="requester_target_unique",
            )
        except Exception as conn_idx_err:
            logger.warning(f"  - connections unique compound index skipped: {conn_idx_err}")

        await db.connections.create_index([("target_id", 1), ("status", 1)])
        await db.connections.create_index([("requester_id", 1), ("status", 1)])
        logger.info("  - connections indexes created")
        
        # ============== FEED POSTS COLLECTION ==============
        await db.feed_posts.create_index("id", unique=True)
        await db.feed_posts.create_index("author_id")
        await db.feed_posts.create_index("created_at")
        await db.feed_posts.create_index("post_type")
        await db.feed_posts.create_index("is_flagged")
        # Compound for feed queries
        await db.feed_posts.create_index([("created_at", -1), ("author_id", 1)])
        logger.info("  - feed_posts indexes created")
        
        # ============== SOLUTIONS COLLECTION ==============
        await db.solutions.create_index("id", unique=True)
        await db.solutions.create_index("author_id")
        await db.solutions.create_index("status")
        await db.solutions.create_index("created_at")
        await db.solutions.create_index("tags")
        await db.solutions.create_index("view_count")
        await db.solutions.create_index("consensus_score")
        await db.solutions.create_index("metric_category")
        # Sector tags array index for $all queries
        await db.solutions.create_index("sector_tags")
        # Text search
        await db.solutions.create_index([
            ("title", "text"),
            ("content", "text")
        ], name="solutions_text_search")
        # Compound indexes for filtering and sorting
        await db.solutions.create_index([("status", 1), ("created_at", -1)])
        await db.solutions.create_index([("sector_tags", 1), ("created_at", -1)])
        await db.solutions.create_index([("view_count", -1), ("created_at", -1)])
        await db.solutions.create_index([("consensus_score", -1), ("created_at", -1)])
        logger.info("  - solutions indexes created")
        
        # ============== EVENTS COLLECTION ==============
        await db.events.create_index("id", unique=True)
        await db.events.create_index("creator_id")
        await db.events.create_index("start_time")
        await db.events.create_index("status")
        await db.events.create_index("event_type")
        # Text search index for events (for /events/search endpoint)
        await db.events.create_index([
            ("title", "text"),
            ("description", "text"),
            ("organizer_name", "text")
        ], name="events_text_search")
        # Compound for upcoming events
        await db.events.create_index([("status", 1), ("start_time", 1)])
        logger.info("  - events indexes created")
        
        # ============== EVENT CO-HOST AUDIT COLLECTION ==============
        await db.event_cohost_audit.create_index("id")
        await db.event_cohost_audit.create_index("event_id")
        await db.event_cohost_audit.create_index("target_user_id")
        await db.event_cohost_audit.create_index("actor_user_id")
        await db.event_cohost_audit.create_index("action")
        await db.event_cohost_audit.create_index("timestamp")
        # Compound for audit queries
        await db.event_cohost_audit.create_index([("event_id", 1), ("timestamp", -1)])
        logger.info("  - event_cohost_audit indexes created")
        
        # ============== EVENT CO-HOST INVITES COLLECTION ==============
        await db.event_cohost_invites.create_index("id", unique=True)
        await db.event_cohost_invites.create_index("event_id")
        await db.event_cohost_invites.create_index("email")
        await db.event_cohost_invites.create_index("invite_token", unique=True)
        await db.event_cohost_invites.create_index("status")
        await db.event_cohost_invites.create_index("expires_at")
        # Compound for finding pending invites
        await db.event_cohost_invites.create_index([("event_id", 1), ("status", 1)])
        logger.info("  - event_cohost_invites indexes created")
        
        # ============== WAR ROOMS COLLECTION ==============
        await db.war_rooms.create_index("id", unique=True)
        await db.war_rooms.create_index("created_by")
        await db.war_rooms.create_index("status")
        await db.war_rooms.create_index("created_at")
        await db.war_rooms.create_index("members")
        # Active rooms by member
        await db.war_rooms.create_index([("status", 1), ("members", 1)])
        logger.info("  - war_rooms indexes created")
        
        # ============== VR ROOMS COLLECTION ==============
        await db.vr_rooms.create_index("id", unique=True)
        await db.vr_rooms.create_index("created_by")
        await db.vr_rooms.create_index("status")
        await db.vr_rooms.create_index("chamber_type")
        await db.vr_rooms.create_index("created_at")
        await db.vr_rooms.create_index("participants.user_id")
        # Active rooms by type
        await db.vr_rooms.create_index([("status", 1), ("chamber_type", 1)])
        # Active rooms list
        await db.vr_rooms.create_index([("status", 1), ("is_private", 1), ("created_at", -1)])
        logger.info("  - vr_rooms indexes created")
        
        # ============== VR ROOM MESSAGES COLLECTION ==============
        await db.vr_room_messages.create_index("id", unique=True)
        await db.vr_room_messages.create_index("room_id")
        await db.vr_room_messages.create_index("user_id")
        await db.vr_room_messages.create_index("created_at")
        # Chat history query
        await db.vr_room_messages.create_index([("room_id", 1), ("created_at", 1)])
        # Unread messages
        await db.vr_room_messages.create_index([("room_id", 1), ("read_by", 1)])
        logger.info("  - vr_room_messages indexes created")
        
        # ============== MESSAGES COLLECTION (DIRECT MESSAGING) ==============
        await db.messages.create_index("id", unique=True)
        await db.messages.create_index("sender_id")
        await db.messages.create_index("recipient_id")
        await db.messages.create_index("created_at")
        # Conversation query: find messages between two users
        await db.messages.create_index([("sender_id", 1), ("recipient_id", 1), ("created_at", -1)])
        await db.messages.create_index([("recipient_id", 1), ("read_at", 1)])
        # Soft delete filtering
        await db.messages.create_index([("sender_id", 1), ("deleted_by_sender", 1)])
        await db.messages.create_index([("recipient_id", 1), ("deleted_by_recipient", 1)])
        logger.info("  - messages indexes created")
        
        # ============== CRISIS FLAGS COLLECTION ==============
        await db.crisis_flags.create_index("id", unique=True)
        await db.crisis_flags.create_index("content_type")
        await db.crisis_flags.create_index("content_id")
        await db.crisis_flags.create_index("flagged_by")
        await db.crisis_flags.create_index("reason")
        await db.crisis_flags.create_index("severity")
        await db.crisis_flags.create_index("status")
        await db.crisis_flags.create_index("moderator_id")
        await db.crisis_flags.create_index("created_at")
        await db.crisis_flags.create_index("resolved_at")
        # Compound indexes
        await db.crisis_flags.create_index([("status", 1), ("severity", 1), ("created_at", -1)])
        await db.crisis_flags.create_index([("flagged_by", 1), ("created_at", -1)])
        logger.info("  - crisis_flags indexes created")
        
        # ============== CRISIS RESOURCES COLLECTION ==============
        await db.crisis_resources.create_index("id", unique=True)
        await db.crisis_resources.create_index("country_code", unique=True)
        await db.crisis_resources.create_index("is_active")
        logger.info("  - crisis_resources indexes created")
        
        # ============== CRISIS AUDIT LOGS COLLECTION ==============
        await db.crisis_audit_logs.create_index("id", unique=True)
        await db.crisis_audit_logs.create_index("crisis_flag_id")
        await db.crisis_audit_logs.create_index("action")
        await db.crisis_audit_logs.create_index("actor_id")
        await db.crisis_audit_logs.create_index("actor_type")
        await db.crisis_audit_logs.create_index("timestamp")
        # Compound index for flag audit trail
        await db.crisis_audit_logs.create_index([("crisis_flag_id", 1), ("timestamp", 1)])
        logger.info("  - crisis_audit_logs indexes created")
        
        # ============== CRISIS PLAYBOOKS COLLECTION ==============
        await db.crisis_playbooks.create_index("id", unique=True)
        await db.crisis_playbooks.create_index("trigger_reason")
        await db.crisis_playbooks.create_index("severity")
        await db.crisis_playbooks.create_index("is_active")
        logger.info("  - crisis_playbooks indexes created")
        
        # ============== PULSE AI COLLECTIONS ==============
        await db.pulse_briefings.create_index("id", unique=True)
        await db.pulse_briefings.create_index("user_id")
        await db.pulse_briefings.create_index("date")
        await db.pulse_briefings.create_index("generated_at")
        # TTL: auto-expire briefings after 30 days
        try:
            await db.pulse_briefings.create_index("generated_at", expireAfterSeconds=30 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_briefings indexes created")
        
        await db.pulse_conversations.create_index("id", unique=True)
        await db.pulse_conversations.create_index("user_id")
        await db.pulse_conversations.create_index("session_id")
        await db.pulse_conversations.create_index("last_message_at")
        # TTL: auto-expire conversations after 7 days of inactivity
        try:
            await db.pulse_conversations.create_index("last_message_at", expireAfterSeconds=7 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_conversations indexes created")
        
        await db.pulse_memory.create_index("id", unique=True)
        await db.pulse_memory.create_index("user_id", unique=True)
        await db.pulse_memory.create_index("updated_at")
        logger.info("  - pulse_memory indexes created")
        
        await db.pulse_action_log.create_index("id", unique=True)
        await db.pulse_action_log.create_index("user_id")
        await db.pulse_action_log.create_index("executed_at")
        await db.pulse_action_log.create_index("status")
        # TTL: auto-expire action logs after 30 days
        try:
            await db.pulse_action_log.create_index("executed_at", expireAfterSeconds=30 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_action_log indexes created")
        
        await db.pulse_quota.create_index("id", unique=True)
        await db.pulse_quota.create_index([("user_id", 1), ("date", 1)], unique=True)
        await db.pulse_quota.create_index("date")
        # TTL: auto-expire quota records after 2 days
        try:
            await db.pulse_quota.create_index("date", expireAfterSeconds=2 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_quota indexes created")
        
        # ============== PULSE NOTIFICATIONS ==============
        await db.pulse_notifications.create_index("id", unique=True)
        await db.pulse_notifications.create_index("user_id")
        await db.pulse_notifications.create_index("created_at")
        await db.pulse_notifications.create_index("read")
        # Compound: unread notifications per user
        await db.pulse_notifications.create_index([("user_id", 1), ("read", 1), ("created_at", -1)])
        # TTL: auto-expire after 7 days
        try:
            await db.pulse_notifications.create_index("created_at", expireAfterSeconds=7 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_notifications indexes created")
        
        # ============== PULSE REMINDERS ==============
        await db.pulse_reminders.create_index("id", unique=True)
        await db.pulse_reminders.create_index("user_id")
        await db.pulse_reminders.create_index("reminder_at")
        # TTL: expire reminders after 1 year (in case not delivered)
        try:
            await db.pulse_reminders.create_index("reminder_at", expireAfterSeconds=365 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_reminders indexes created")
        
        # ============== COUNCIL ROOM INSIGHTS ==============
        await db.council_room_insights.create_index("id", unique=True)
        await db.council_room_insights.create_index("room_id")
        await db.council_room_insights.create_index("generated_at")
        # TTL: auto-expire insights after 90 days
        try:
            await db.council_room_insights.create_index("generated_at", expireAfterSeconds=90 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - council_room_insights indexes created")
        
        # ============== PULSE FEEDBACK ==============
        await db.pulse_feedback.create_index("id", unique=True)
        await db.pulse_feedback.create_index("user_id")
        await db.pulse_feedback.create_index("created_at")
        # TTL: auto-expire feedback after 30 days
        try:
            await db.pulse_feedback.create_index("created_at", expireAfterSeconds=30 * 24 * 60 * 60)
        except Exception:
            pass
        logger.info("  - pulse_feedback indexes created")
        
        # ============== NOTIFICATIONS COLLECTION ==============
        await db.notifications.create_index("id", unique=True)
        await db.notifications.create_index("user_id")
        await db.notifications.create_index("read")
        await db.notifications.create_index("created_at")
        # Unread notifications
        await db.notifications.create_index([("user_id", 1), ("read", 1), ("created_at", -1)])
        logger.info("  - notifications indexes created")
        
        # ============== REPORTS COLLECTION ==============
        await db.reports.create_index("id", unique=True)
        await db.reports.create_index("reported_by")
        await db.reports.create_index("status")
        await db.reports.create_index("content_type")
        await db.reports.create_index("created_at")
        # Admin queue
        await db.reports.create_index([("status", 1), ("created_at", -1)])
        logger.info("  - reports indexes created")
        
        # ============== IMPACT RECEIPTS (BLOCKCHAIN) ==============
        await db.impact_receipts.create_index("id", unique=True)
        await db.impact_receipts.create_index("user_id")
        await db.impact_receipts.create_index("block_number")
        await db.impact_receipts.create_index("hash", unique=True)
        await db.impact_receipts.create_index("timestamp")
        logger.info("  - impact_receipts indexes created")
        
        # ============== EMAIL LOGS (MODERATION) ==============
        await db.email_logs.create_index("id", unique=True)
        await db.email_logs.create_index("type")
        # TTL index to auto-delete old logs after 30 days
        try:
            await db.email_logs.create_index(
                "created_at",
                expireAfterSeconds=30 * 24 * 60 * 60,
                name="email_logs_ttl"
            )
        except Exception:
            pass  # Index already exists with different options
        logger.info("  - email_logs indexes created")
        
        # ============== SESSIONS (FOR FUTURE USE) ==============
        await db.sessions.create_index("user_id")
        await db.sessions.create_index("token", unique=True)
        # TTL for session expiry
        await db.sessions.create_index(
            "created_at",
            expireAfterSeconds=24 * 60 * 60,  # 24 hours
            name="sessions_ttl"
        )
        logger.info("  - sessions indexes created")
        
        # ============== PHONE OTPS (FOR FUTURE USE) ==============
        await db.phone_otps.create_index("phone")
        await db.phone_otps.create_index("user_id")
        # TTL for OTP expiry (5 minutes)
        await db.phone_otps.create_index(
            "created_at",
            expireAfterSeconds=300,
            name="phone_otps_ttl"
        )
        logger.info("  - phone_otps indexes created")
        
        # ============== API CONFIGS (ADMIN) ==============
        await db.api_configs.create_index("service", unique=True)
        await db.api_configs.create_index("enabled")
        await db.api_configs.create_index("updated_at")
        logger.info("  - api_configs indexes created")
        
        # ============== COMPLIANCE COLLECTIONS ==============
        await db.compliance_documents.create_index("id", unique=True)
        await db.compliance_documents.create_index("document_type")
        await db.compliance_documents.create_index("region")
        await db.compliance_documents.create_index("is_active")
        await db.compliance_documents.create_index("created_at")
        logger.info("  - compliance_documents indexes created")
        
        await db.user_consents.create_index("id", unique=True)
        await db.user_consents.create_index("user_id")
        await db.user_consents.create_index("document_id")
        await db.user_consents.create_index("accepted_at")
        await db.user_consents.create_index([("user_id", 1), ("document_id", 1)])
        logger.info("  - user_consents indexes created")
        
        await db.footer_links.create_index("id", unique=True)
        await db.footer_links.create_index("order")
        await db.footer_links.create_index("is_visible")
        logger.info("  - footer_links indexes created")
        
        await db.compliance_badges.create_index("id", unique=True)
        await db.compliance_badges.create_index("order")
        await db.compliance_badges.create_index("is_visible")
        logger.info("  - compliance_badges indexes created")
        
        await db.compliance_exports.create_index("id", unique=True)
        await db.compliance_exports.create_index("generated_at")
        logger.info("  - compliance_exports indexes created")
        
        # ============== PASSWORD RESETS ==============
        await db.password_resets.create_index("user_id")
        await db.password_resets.create_index("token", unique=True)
        # Auto-expire password reset tokens after 1 hour
        try:
            await db.password_resets.create_index(
                "created_at",
                expireAfterSeconds=3600,
                name="password_resets_ttl"
            )
        except Exception:
            pass
        logger.info("  - password_resets indexes created")
        
        # ============== PASSKEY CHALLENGES ==============
        await db.passkey_challenges.create_index("user_id")
        # Auto-expire challenges after 5 minutes
        try:
            await db.passkey_challenges.create_index(
                "expires_at",
                expireAfterSeconds=0,
                name="passkey_challenges_ttl"
            )
        except Exception:
            pass
        logger.info("  - passkey_challenges indexes created")
        
        # ============== PASSKEYS ==============
        await db.passkeys.create_index("user_id")
        await db.passkeys.create_index("credential_id", unique=True)
        logger.info("  - passkeys indexes created")
        
        # ============== TOKEN BLACKLIST (FALLBACK FOR REDIS) ==============
        try:
            await db.token_blacklist.drop_index("expires_at_1")
        except Exception:
            pass  # Index might not exist
        await db.token_blacklist.create_index("token_prefix")
        await db.token_blacklist.create_index("expires_at", expireAfterSeconds=0, name="token_blacklist_ttl")
        logger.info("  - token_blacklist indexes created")
        
        # ============== SECURITY EVENTS ==============
        await db.security_events.create_index("event_type")
        await db.security_events.create_index("created_at")
        await db.security_events.create_index("ip_address")
        await db.security_events.create_index([("event_type", 1), ("created_at", -1)])
        # TTL: auto-expire security events after 90 days
        try:
            await db.security_events.create_index(
                "created_at",
                expireAfterSeconds=90 * 24 * 60 * 60,
                name="security_events_ttl"
            )
        except Exception:
            pass
        logger.info("  - security_events indexes created")
        
        # ============== PAYOUTS COLLECTION ==============
        await db.payouts.create_index("id", unique=True)
        await db.payouts.create_index("event_id")
        await db.payouts.create_index("organizer_id")
        await db.payouts.create_index("status")
        await db.payouts.create_index("created_at")
        logger.info("  - payouts indexes created")
        
        # ============== REFUNDS COLLECTION ==============
        await db.refunds.create_index("id", unique=True)
        await db.refunds.create_index("ticket_id")
        await db.refunds.create_index("event_id")
        await db.refunds.create_index("status")
        await db.refunds.create_index("created_at")
        logger.info("  - refunds indexes created")
        
        # ============== WAR ROOMS MILESTONES (C8) ==============
        await db.war_rooms_milestones.create_index("id", unique=True)
        await db.war_rooms_milestones.create_index("war_room_id")
        await db.war_rooms_milestones.create_index("status")
        await db.war_rooms_milestones.create_index([("war_room_id", 1), ("status", 1)])
        logger.info("  - war_rooms_milestones indexes created")
        
        # ============== PRIVACY SETTINGS (C4) ==============
        # Dedup before adding the unique index on user_id (fixes E11000 on legacy rows)
        try:
            pipeline = [
                {"$group": {"_id": "$user_id", "count": {"$sum": 1}, "ids": {"$push": "$_id"}}},
                {"$match": {"count": {"$gt": 1}}},
            ]
            dupes = await db.privacy_settings.aggregate(pipeline).to_list(length=None)
            for dup in dupes:
                # Keep the first row, drop the rest
                ids_to_remove = dup["ids"][1:]
                if ids_to_remove:
                    await db.privacy_settings.delete_many({"_id": {"$in": ids_to_remove}})
                    logger.info(f"  - privacy_settings: removed {len(ids_to_remove)} duplicate rows for user_id={dup['_id']}")
        except Exception as dedup_err:
            logger.warning(f"  - privacy_settings dedup skipped: {dedup_err}")

        try:
            await db.privacy_settings.create_index("user_id", unique=True)
        except Exception as idx_err:
            logger.warning(f"  - privacy_settings user_id unique index skipped: {idx_err}")
        await db.privacy_settings.create_index("updated_at")
        logger.info("  - privacy_settings indexes created")
        
        # ============== PUSH SUBSCRIPTIONS (FOR MESSAGES) ==============
        await db.push_subscriptions.create_index("user_id")
        await db.push_subscriptions.create_index("endpoint", unique=True)
        await db.push_subscriptions.create_index("updated_at")
        logger.info("  - push_subscriptions indexes created")
        
        # ============== DATA EXPORT REQUESTS (C4) ==============
        await db.data_export_requests.create_index("id", unique=True)
        await db.data_export_requests.create_index("user_id")
        await db.data_export_requests.create_index("created_at")
        logger.info("  - data_export_requests indexes created")
        
        # ============== DATA DELETION REQUESTS (C4) ==============
        await db.data_deletion_requests.create_index("id", unique=True)
        await db.data_deletion_requests.create_index("user_id")
        await db.data_deletion_requests.create_index("created_at")
        logger.info("  - data_deletion_requests indexes created")
        
        # ============== COMPLIANCE AUDIT LOGS (C4) ==============
        await db.compliance_audit_logs.create_index("id", unique=True)
        await db.compliance_audit_logs.create_index("timestamp")
        await db.compliance_audit_logs.create_index("user_id")
        await db.compliance_audit_logs.create_index("document_id")
        await db.compliance_audit_logs.create_index("action")
        logger.info("  - compliance_audit_logs indexes created")
        
        # ============== TICKETS (H8) ==============
        await db.tickets.create_index("id", unique=True)
        await db.tickets.create_index("user_id")
        await db.tickets.create_index("event_id")
        await db.tickets.create_index("stripe_session_id", unique=True)
        await db.tickets.create_index("status")
        await db.tickets.create_index([("user_id", 1), ("event_id", 1)], unique=True)
        logger.info("  - tickets indexes created")
        
        # ============== PUBLIC KEYS (H9) ==============
        await db.public_keys.create_index("id", unique=True)
        await db.public_keys.create_index("user_id")
        await db.public_keys.create_index([("user_id", 1), ("is_active", 1)])
        logger.info("  - public_keys indexes created")
        
        # ============== NOTIFICATION PREFERENCES ==============
        await db.notification_preferences.create_index("user_id", unique=True)
        await db.notification_preferences.create_index("updated_at")
        logger.info("  - notification_preferences indexes created")
        
        # ============== DIGEST ITEMS ==============
        await db.digest_items.create_index("user_id")
        await db.digest_items.create_index("digest_frequency")
        await db.digest_items.create_index("digest_sent")
        # Compound index for efficient digest retrieval
        await db.digest_items.create_index([
            ("user_id", 1),
            ("digest_frequency", 1),
            ("digest_sent", 1),
            ("created_at", 1)
        ])
        # TTL index to auto-remove old digest items (7 days).
        # Drop & recreate if the existing index lacks expireAfterSeconds (legacy).
        try:
            await db.digest_items.create_index("created_at", expireAfterSeconds=604800)
        except Exception as ttl_err:
            if "IndexOptionsConflict" in str(ttl_err) or "code: 85" in str(ttl_err) or "different options" in str(ttl_err):
                try:
                    await db.digest_items.drop_index("created_at_1")
                    await db.digest_items.create_index("created_at", expireAfterSeconds=604800)
                    logger.info("  - digest_items: rebuilt TTL on created_at (7d)")
                except Exception as rebuild_err:
                    logger.warning(f"  - digest_items TTL rebuild skipped: {rebuild_err}")
            else:
                raise
        logger.info("  - digest_items indexes created")
        
        # ============== RBAC COLLECTIONS ==============
        # Admin roles collection
        await db.admin_roles.create_index("role_id", unique=True)
        await db.admin_roles.create_index("name")
        await db.admin_roles.create_index("is_system")
        await db.admin_roles.create_index("is_root")
        logger.info("  - admin_roles indexes created")
        
        # Admin accounts collection
        await db.admin_accounts.create_index("admin_id", unique=True)
        await db.admin_accounts.create_index("email", unique=True)
        await db.admin_accounts.create_index("role_id")
        await db.admin_accounts.create_index("is_active")
        await db.admin_accounts.create_index("is_super_admin")
        await db.admin_accounts.create_index("created_at")
        logger.info("  - admin_accounts indexes created")
        
        # Admin activity log collection
        await db.admin_activity_log.create_index("id", unique=True)
        await db.admin_activity_log.create_index("admin_id")
        await db.admin_activity_log.create_index("action")
        await db.admin_activity_log.create_index("target_admin_id")
        await db.admin_activity_log.create_index([("timestamp", -1)])
        await db.admin_activity_log.create_index([("admin_id", 1), ("timestamp", -1)])
        logger.info("  - admin_activity_log indexes created")
        
        # Admin sessions collection
        await db.admin_sessions.create_index("session_id", unique=True)
        await db.admin_sessions.create_index("admin_id")
        await db.admin_sessions.create_index("is_active")
        await db.admin_sessions.create_index([("last_activity", -1)])
        await db.admin_sessions.create_index([("admin_id", 1), ("is_active", 1)])
        logger.info("  - admin_sessions indexes created")
        
        # ============== MESSAGES COLLECTION ENHANCED INDEXES ==============
        # Index for parent_message_id (threading)
        await db.messages.create_index("parent_message_id")
        # Index for pinned messages (per group)
        await db.messages.create_index([("group_id", 1), ("pinned", -1)])
        await db.messages.create_index([("recipient_id", 1), ("pinned", -1)])
        # Index for delivery_status
        await db.messages.create_index([("recipient_id", 1), ("delivery_status", 1)])
        # Index for reply_count
        await db.messages.create_index([("group_id", 1), ("reply_count", -1)])
        # Compound index for conversation queries with new fields
        await db.messages.create_index([("group_id", 1), ("created_at", -1)])
        logger.info("  - messages enhanced indexes created")

        # ============== GROUP INVITE LINKS COLLECTION ==============
        await db.group_invite_links.create_index("id", unique=True)
        await db.group_invite_links.create_index("group_id")
        await db.group_invite_links.create_index("code", unique=True)
        await db.group_invite_links.create_index("created_by")
        await db.group_invite_links.create_index("is_active")
        await db.group_invite_links.create_index("expires_at")
        # Compound for active invites per group
        await db.group_invite_links.create_index([("group_id", 1), ("is_active", 1)])
        logger.info("  - group_invite_links indexes created")

        # ============== CONVERSATION SETTINGS COLLECTION ==============
        await db.conversation_settings.create_index("id", unique=True)
        await db.conversation_settings.create_index("user_id")
        await db.conversation_settings.create_index("conversation_id")
        # Compound: unique user+conversation
        try:
            await db.conversation_settings.create_index([("user_id", 1), ("conversation_id", 1)], unique=True)
        except Exception:
            logger.warning("  - conversation_settings compound index skipped (duplicate nulls)")
        await db.conversation_settings.create_index([("user_id", 1), ("muted", 1)])
        await db.conversation_settings.create_index([("user_id", 1), ("archived", 1)])
        logger.info("  - conversation_settings indexes created")

        # ============== MESSAGE DRAFTS COLLECTION ==============
        await db.message_drafts.create_index("id", unique=True)
        await db.message_drafts.create_index("user_id")
        await db.message_drafts.create_index("conversation_id")
        await db.message_drafts.create_index("updated_at")
        # Compound: unique user+conversation
        try:
            await db.message_drafts.create_index([("user_id", 1), ("conversation_id", 1)], unique=True)
        except Exception:
            logger.warning("  - message_drafts compound index skipped (duplicate nulls)")
        logger.info("  - message_drafts indexes created")

        # ============== TYPING INDICATORS COLLECTION ==============
        await db.typing_indicators.create_index("id", unique=True)
        await db.typing_indicators.create_index("group_id")
        await db.typing_indicators.create_index("user_id")
        await db.typing_indicators.create_index("updated_at")
        # Compound for group typing queries
        await db.typing_indicators.create_index([("group_id", 1), ("updated_at", -1)])
        # TTL: typing indicators should auto-expire after 10 seconds
        try:
            await db.typing_indicators.create_index(
                "updated_at",
                expireAfterSeconds=10,
                name="typing_indicators_ttl"
            )
        except Exception:
            pass  # Index may already exist with different options
        logger.info("  - typing_indicators indexes created")
        
        logger.info("All MongoDB indexes created successfully!")
        
    except Exception as e:
        logger.error(f"Failed to create indexes: {e}")
        raise


async def get_index_stats(db: AsyncIOMotorDatabase) -> dict:
    """Get index statistics for all collections"""
    stats = {}
    
    collections = await db.list_collection_names()
    
    for collection_name in collections:
        try:
            indexes = await db[collection_name].index_information()
            stats[collection_name] = {
                "index_count": len(indexes),
                "indexes": list(indexes.keys())
            }
        except Exception as e:
            stats[collection_name] = {"error": str(e)}
    
    return stats

