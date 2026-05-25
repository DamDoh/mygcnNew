"""
Pulse AI Database Migrations
Creates new collections needed for Pulse AI features.
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime, timedelta


async def create_pulse_collections(db: AsyncIOMotorDatabase):
    """Create all Pulse AI collections with proper indexes."""

    # 0. council_messages — council room message history
    if "council_messages" not in await db.list_collection_names():
        await db.create_collection("council_messages")
    await db.council_messages.create_index("room_id")
    await db.council_messages.create_index([("room_id", 1), ("created_at", -1)])
    await db.council_messages.create_index("created_at", expireAfterSeconds=7776000)

    # 0b. council_room_read — track last-read timestamps per user per room
    if "council_room_read" not in await db.list_collection_names():
        await db.create_collection("council_room_read")
    await db.council_room_read.create_index(
        [("user_id", 1), ("room_id", 1)], unique=True
    )

    # 1. pulse_briefings — daily briefings per user
    if "pulse_briefings" not in await db.list_collection_names():
        await db.create_collection("pulse_briefings")
    await db.pulse_briefings.create_index("user_id")
    await db.pulse_briefings.create_index([("user_id", 1), ("date", 1)], unique=True)
    await db.pulse_briefings.create_index("generated_at", expireAfterSeconds=2592000)

    # 2. pulse_conversations — chat history
    if "pulse_conversations" not in await db.list_collection_names():
        await db.create_collection("pulse_conversations")
    await db.pulse_conversations.create_index("user_id")
    await db.pulse_conversations.create_index([("user_id", 1), ("session_id", 1)])
    await db.pulse_conversations.create_index("last_message_at", expireAfterSeconds=604800)

    # 3. pulse_memory — persistent AI memory
    if "pulse_memory" not in await db.list_collection_names():
        await db.create_collection("pulse_memory")
    await db.pulse_memory.create_index("user_id", unique=True)
    await db.pulse_memory.create_index("updated_at")

    # 4. pulse_action_log — audit trail
    if "pulse_action_log" not in await db.list_collection_names():
        await db.create_collection("pulse_action_log")
    await db.pulse_action_log.create_index("user_id")
    await db.pulse_action_log.create_index("executed_at", expireAfterSeconds=2592000)
    await db.pulse_action_log.create_index([("user_id", 1), ("executed_at", -1)])

    # 5. pulse_quota — daily usage tracking
    if "pulse_quota" not in await db.list_collection_names():
        await db.create_collection("pulse_quota")
    await db.pulse_quota.create_index([("user_id", 1), ("date", 1)], unique=True)
    await db.pulse_quota.create_index("date", expireAfterSeconds=172800)

    # 6. pulse_notifications — proactive alerts
    if "pulse_notifications" not in await db.list_collection_names():
        await db.create_collection("pulse_notifications")
    await db.pulse_notifications.create_index("user_id")
    await db.pulse_notifications.create_index("created_at", expireAfterSeconds=604800)
    await db.pulse_notifications.create_index([("user_id", 1), ("read", 1), ("created_at", -1)])

    # 7. pulse_reminders — user reminders
    if "pulse_reminders" not in await db.list_collection_names():
        await db.create_collection("pulse_reminders")
    await db.pulse_reminders.create_index("user_id")
    await db.pulse_reminders.create_index("reminder_at", expireAfterSeconds=31536000)

    # 8. pulse_read_state — DEPRECATED: Not used. Read state is tracked via council_room_read collection.
    # Kept for backward compatibility but will be removed in future.
    # if "pulse_read_state" not in await db.list_collection_names():
    #     await db.create_collection("pulse_read_state")
    # await db.pulse_read_state.create_index(
    #     [("user_id", 1), ("room_id", 1)], unique=True
    # )

    # 9. council_room_insights — AI-generated insights
    if "council_room_insights" not in await db.list_collection_names():
        await db.create_collection("council_room_insights")
    await db.council_room_insights.create_index("room_id")
    await db.council_room_insights.create_index("generated_at", expireAfterSeconds=7776000)

    # 10. pulse_feedback — user feedback on AI responses
    if "pulse_feedback" not in await db.list_collection_names():
        await db.create_collection("pulse_feedback")
    await db.pulse_feedback.create_index("user_id")
    await db.pulse_feedback.create_index("created_at", expireAfterSeconds=2592000)

    print("All Pulse AI collections created with indexes")


async def drop_pulse_collections(db: AsyncIOMotorDatabase):
    """Drop all Pulse AI collections (use with caution - for dev/reset only)."""
    collections = [
        "council_messages", "council_room_read",
        "pulse_briefings", "pulse_conversations", "pulse_memory",
        "pulse_action_log", "pulse_quota", "pulse_notifications",
        "pulse_reminders", "pulse_read_state", "council_room_insights",
        "pulse_feedback",
    ]
    for name in collections:
        if name in await db.list_collection_names():
            await db[name].drop()
            print(f"  Dropped {name}")


async def migrate_existing_data(db: AsyncIOMotorDatabase):
    """Migrate existing data to new Pulse AI schema."""
    existing = await db.gamification.find({}).to_list(500)
    for doc in existing:
        if doc:
            user_id = doc.get("user_id")
            if user_id:
                today = datetime.utcnow().strftime("%Y-%m-%d")
                await db.pulse_quota.update_one(
                    {"user_id": user_id, "date": today},
                    {"$setOnInsert": {
                        "requests": 0, "tokens_used": 0,
                        "cost_usd": 0.0, "date": today,
                    }},
                    upsert=True,
                )
    count = await db.pulse_conversations.count_documents({})
    if count == 0:
        print("  No conversation migration needed (empty)")
    print("  Existing data migration complete")