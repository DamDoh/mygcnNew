"""
Pulse AI Shared Context Components
Reusable functions to fetch individual pieces of user context.
Used by both full context assembler and targeted chat context.
"""
import json
from datetime import datetime, timedelta
from core.database import get_database
from core.cache import cache_manager


async def get_profile(user_id: str, db) -> dict:
    """Get user profile data."""
    cache_key = f"pulse:profile:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    user = await db.users.find_one({"id": user_id})
    if not user:
        return {}

    profile = {
        "user_id": user.get("id") or str(user.get("_id", "")),
        "full_name": user.get("full_name", ""),
        "sector": user.get("sector", ""),
        "trust_tier": user.get("trust_tier", "Bronze"),
        "trust_score": user.get("impact_points", 0),
        "country": user.get("country", ""),
        "headline": user.get("headline", ""),
        "skills": user.get("skills", []),
        "languages": user.get("languages", []),
        "preferred_language": user.get("preferred_language", "English"),
    }

    await cache_manager.set(cache_key, json.dumps(profile, default=str), ttl=300)
    return profile


async def get_council_room_context(user_id: str, db) -> dict:
    """Get all council room data relevant to this user."""
    cache_key = f"pulse:council_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    rooms = await db.council_rooms.find(
        {"members.user_id": user_id, "deleted_at": None}
    ).to_list(50)

    now = datetime.utcnow()
    context = {
        "all_rooms": [],
        "active_rooms": [],
        "pending_commitments": [],
        "overdue_tasks": [],
        "open_decisions": [],
        "rooms_needing_attention": [],
        "upcoming_meetings": [],
    }

    for room in rooms:
        unread = await _count_unread(room["_id"], user_id, db)
        room_summary = {
            "id": str(room["_id"]),
            "title": room.get("title", ""),
            "type": room.get("room_type", "standard"),
            "my_role": next(
                (m.get("role") for m in room.get("members", [])
                 if str(m.get("user_id")) == user_id), "member"
            ),
            "unread_messages": unread,
            "last_activity": room.get("last_activity_at"),
            "member_count": len(room.get("members", [])),
            "primary_objective": room.get("objective"),
        }
        context["all_rooms"].append(room_summary)

        # Active rooms (activity in last 48h)
        if room.get("last_activity_at"):
            try:
                last_act = room["last_activity_at"]
                if isinstance(last_act, str):
                    last_act = datetime.fromisoformat(last_act.replace("Z", "+00:00"))
                if (now - last_act) < timedelta(hours=48):
                    context["active_rooms"].append(room_summary)
            except (ValueError, TypeError):
                pass

        # Overdue tasks assigned to this user
        for task in room.get("action_plan", {}).get("tasks", []):
            if str(task.get("assignee_id")) == user_id and task.get("status") != "completed":
                try:
                    due = task.get("due_date")
                    if due:
                        if isinstance(due, str):
                            due = datetime.fromisoformat(due.replace("Z", "+00:00"))
                        if due < now:
                            context["overdue_tasks"].append({
                                "task": task.get("title", ""),
                                "room": room.get("title", ""),
                                "room_id": str(room["_id"]),
                                "due_date": due.isoformat() if hasattr(due, 'isoformat') else str(due),
                                "days_overdue": (now - due).days if hasattr(due, 'days') else 0,
                            })
                except (ValueError, TypeError):
                    pass

        # Open decisions user hasn't voted on
        for decision in room.get("decisions", []):
            if decision.get("status") == "open_for_voting":
                already_voted = any(
                    str(v.get("user_id")) == user_id
                    for v in decision.get("votes", [])
                )
                if not already_voted:
                    try:
                        deadline = decision.get("deadline")
                        if deadline and isinstance(deadline, str):
                            deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
                        context["open_decisions"].append({
                            "decision": decision.get("title", ""),
                            "room": room.get("title", ""),
                            "room_id": str(room["_id"]),
                            "deadline": deadline.isoformat() if deadline else None,
                        })
                    except (ValueError, TypeError):
                        context["open_decisions"].append({
                            "decision": decision.get("title", ""),
                            "room": room.get("title", ""),
                            "room_id": str(room["_id"]),
                            "deadline": decision.get("deadline"),
                        })

        # Pending commitments
        for c in room.get("commitments", []):
            if str(c.get("user_id")) == user_id and c.get("status") == "pending":
                context["pending_commitments"].append({
                    "commitment": c.get("text", ""),
                    "room": room.get("title", ""),
                    "room_id": str(room["_id"]),
                    "deadline": c.get("deadline"),
                })

        # Rooms needing attention (unread > 24h)
        if unread > 0:
            context["rooms_needing_attention"].append(room_summary)

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=300)
    return context


async def _count_unread(room_id: str, user_id: str, db) -> int:
    """Count unread messages in a council room for a user."""
    read_state = await db.council_room_read.find_one({
        "room_id": room_id,
        "user_id": user_id
    })
    last_read = read_state.get("last_read_at") if read_state else None

    if last_read:
        try:
            if isinstance(last_read, str):
                last_read = datetime.fromisoformat(last_read.replace("Z", "+00:00"))
            return await db.council_messages.count_documents({
                "room_id": room_id,
                "created_at": {"$gt": last_read}
            })
        except (ValueError, TypeError):
            pass
    # No read state or invalid: count all
    return await db.council_messages.count_documents({"room_id": room_id})


async def get_solutions_context(user_id: str, db) -> dict:
    """Get solutions context for the user."""
    cache_key = f"pulse:solutions_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    authored = await db.solutions.find({"author_id": user_id}).to_list(10)
    collaborating = await db.solutions.find({"collaborators.user_id": user_id}).to_list(10)
    try:
        voted_cursor = db.solution_votes.find({"user_id": user_id})
        voted_ids = [v["solution_id"] async for v in voted_cursor] if hasattr(voted_cursor, '__aiter__') else []
    except:
        voted_ids = []
    voted = await db.solutions.find({"id": {"$in": voted_ids[:10]}}).to_list(10) if voted_ids else []

    # Trending: get top solutions by votes in last 7 days
    try:
        trending = await db.solutions.aggregate([
            {"$match": {"created_at": {"$gte": (datetime.utcnow() - timedelta(days=7)).isoformat()}}},
            {"$sort": {"votes_count": -1}},
            {"$limit": 5}
        ]).to_list(5)
    except:
        trending = []

    context = {
        "authored_solutions": [{"id": str(s["_id"]), "title": s.get("title"), "status": s.get("status", "draft")} for s in authored],
        "collaborating_solutions": [{"id": str(s["_id"]), "title": s.get("title"), "status": s.get("status", "draft")} for s in collaborating],
        "voted_solutions": [{"id": str(s["_id"]), "title": s.get("title")} for s in voted],
        "trending_in_sector": [{"id": str(s["_id"]), "title": s.get("title"), "votes_count": s.get("votes_count", 0)} for s in trending],
    }

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=300)
    return context


async def get_events_context(user_id: str, db) -> dict:
    """Get events context for the user."""
    cache_key = f"pulse:events_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    rsvps = await db.event_rsvps.find({"user_id": user_id, "status": "confirmed"}).to_list(20)
    event_ids = [rsvp["event_id"] for rsvp in rsvps]
    events = await db.events.find({"_id": {"$in": event_ids}}).to_list(20) if event_ids else []

    now = datetime.utcnow()
    upcoming = []
    today = []
    missed = []

    for event in events:
        event_date = event.get("date")
        if isinstance(event_date, str):
            try:
                event_date = datetime.fromisoformat(event_date.replace('Z', '+00:00'))
            except:
                event_date = None
        if event_date:
            if event_date.date() == now.date():
                today.append({"id": str(event["_id"]), "title": event.get("title"), "time": event_date.time().isoformat()})
            elif event_date > now:
                upcoming.append({"id": str(event["_id"]), "title": event.get("title"), "date": event_date.isoformat()})
            else:
                missed.append({"id": str(event["_id"]), "title": event.get("title"), "date": event_date.isoformat()})

    context = {
        "upcoming_events": upcoming[:10],
        "events_today": today,
        "events_missed": missed[:5],
        "recommended_events": [],
    }

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=300)
    return context


async def get_connections_context(user_id: str, db) -> dict:
    """Get connections context for the user."""
    cache_key = f"pulse:connections_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    recent = await db.connections.find(
        {"$or": [{"requester_id": user_id}, {"target_id": user_id}], "status": "accepted"}
    ).sort("created_at", -1).limit(5).to_list(5)

    recent_connections = []
    for conn in recent:
        other_user_id = conn["target_id"] if conn["requester_id"] == user_id else conn["requester_id"]
        other_user = await db.users.find_one({"id": other_user_id})
        if other_user:
            recent_connections.append({
                "user_id": str(other_user["_id"]),
                "full_name": other_user.get("full_name", ""),
                "sector": other_user.get("sector", ""),
                "connected_at": conn.get("created_at").isoformat() if conn.get("created_at") else "",
            })

    context = {
        "connection_count": len(recent_connections),
        "recent_connections": recent_connections,
        "suggested_connections": [],
        "mutual_connections_with_active": 0,
    }

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=300)
    return context


async def get_feed_context(user_id: str, db) -> dict:
    """Get feed context for the user."""
    cache_key = f"pulse:feed_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached) if isinstance(cached, str) else cached

    # Use feed_posts collection
    unread_count = await db.feed_posts.count_documents({
        "author_id": {"$ne": user_id},
        "read_by": {"$ne": user_id}
    })
    mentions_unread = await db.feed_mentions.count_documents({
        "user_id": user_id,
        "read": False
    })

    # Get user's posts with high engagement
    posts_traction_cursor = db.feed_posts.find(
        {"author_id": user_id}
    ).sort("engagement_score", -1).limit(5)
    posts_traction = []
    async for p in posts_traction_cursor:
        posts_traction.append({
            "id": str(p.get("_id")),
            "content": (p.get("content", "")[:100]),
            "engagement": p.get("engagement_score", 0),
        })

    context = {
        "unread_feed_count": unread_count,
        "mentions_unread": mentions_unread,
        "posts_getting_traction": posts_traction,
        "trending_topics_in_sector": [],
    }

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=60)
    return context


async def get_gamification_context(user_id: str, db) -> dict:
    """Get gamification context for the user."""
    cache_key = f"pulse:gamification_context:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    gamification = await db.gamification.find_one({"user_id": user_id}) or {}

    context = {
        "impact_points": gamification.get("impact_points", 0),
        "points_to_next_tier": gamification.get("points_to_next_tier", 100),
        "weekly_activity_score": gamification.get("weekly_activity_score", 0.0),
        "streak_days": gamification.get("streak_days", 0),
        "incomplete_profile_items": gamification.get("incomplete_profile_items", []),
    }

    await cache_manager.set(cache_key, json.dumps(context, default=str), ttl=300)
    return context


async def get_ai_memory(user_id: str, db) -> dict:
    """Get AI memory for the user."""
    cache_key = f"pulse:ai_memory:{user_id}"
    cached = await cache_manager.get(cache_key)
    if cached:
        return json.loads(cached)

    memory_doc = await db.pulse_memory.find_one({"user_id": user_id})
    ai_memory = memory_doc.get("memory", {}) if memory_doc else {}

    if "preferred_ai_style" not in ai_memory:
        ai_memory["preferred_ai_style"] = "concise"
    if "last_ai_briefing_at" not in ai_memory:
        ai_memory["last_ai_briefing_at"] = None

    await cache_manager.set(cache_key, json.dumps(ai_memory, default=str), ttl=3600)
    return ai_memory
