"""
IP Auto-Ban System for GCN
Automatically blocks IPs after repeated security violations.
Supports configurable ban duration, whitelist, and manual ban/unban.
"""
import uuid
import logging
from datetime import datetime, timezone, timedelta

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)

BAN_COLLECTION = "ip_bans"
WHITELIST_COLLECTION = "ip_whitelist"
BAN_SETTINGS_KEY = "ip_ban_settings"

DEFAULT_BAN_SETTINGS = {
    "auto_ban_enabled": True,
    "ban_duration_hours": 24,
    "failed_login_ban_threshold": 20,
    "rate_limit_ban_threshold": 10,
}


async def get_ban_settings() -> dict:
    """Get current IP ban settings."""
    doc = await db[BAN_SETTINGS_KEY].find_one({"_id": "global"}, {"_id": 0})
    if doc:
        return doc
    settings = {**DEFAULT_BAN_SETTINGS, "_id": "global"}
    try:
        await db[BAN_SETTINGS_KEY].insert_one(settings)
    except Exception:
        pass
    return {k: v for k, v in settings.items() if k != "_id"}


async def update_ban_settings(updates: dict) -> dict:
    """Update ban settings."""
    allowed = {"auto_ban_enabled", "ban_duration_hours", "failed_login_ban_threshold", "rate_limit_ban_threshold"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    await db[BAN_SETTINGS_KEY].update_one(
        {"_id": "global"}, {"$set": filtered}, upsert=True,
    )
    return await get_ban_settings()


async def is_ip_banned(ip: str) -> bool:
    """Check if an IP is currently banned. Uses cache first, falls back to DB."""
    if not ip or ip == "unknown":
        return False

    # Check cache
    if cache_manager.is_available:
        cached = await cache_manager.get(f"ip_ban:{ip}")
        if cached == "banned":
            return True
        if cached == "clear":
            return False

    # Check DB
    now = datetime.now(timezone.utc).isoformat()
    ban = await db[BAN_COLLECTION].find_one({
        "ip_address": ip,
        "active": True,
        "expires_at": {"$gt": now},
    })

    is_banned = ban is not None

    # Cache result for 60 seconds
    if cache_manager.is_available:
        await cache_manager.set(f"ip_ban:{ip}", "banned" if is_banned else "clear", ttl=60)

    return is_banned


async def is_ip_whitelisted(ip: str) -> bool:
    """Check if an IP is whitelisted (never auto-banned)."""
    if not ip:
        return False
    doc = await db[WHITELIST_COLLECTION].find_one({"ip_address": ip})
    return doc is not None


async def ban_ip(ip: str, reason: str, duration_hours: int = 24, banned_by: str = "system") -> dict:
    """Ban an IP address."""
    # Check whitelist first
    if await is_ip_whitelisted(ip):
        logger.info(f"IP {ip} is whitelisted, skipping ban")
        return {"status": "whitelisted", "ip": ip}

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=duration_hours)

    ban_doc = {
        "id": str(uuid.uuid4()),
        "ip_address": ip,
        "reason": reason,
        "banned_by": banned_by,
        "active": True,
        "duration_hours": duration_hours,
        "created_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
    }

    # Upsert: update if already banned, insert if new
    await db[BAN_COLLECTION].update_one(
        {"ip_address": ip, "active": True},
        {"$set": ban_doc},
        upsert=True,
    )

    # Update cache
    if cache_manager.is_available:
        await cache_manager.set(f"ip_ban:{ip}", "banned", ttl=duration_hours * 3600)

    logger.warning(f"IP {ip} banned for {duration_hours}h: {reason}")
    return {"status": "banned", "ip": ip, "expires_at": expires_at.isoformat()}


async def unban_ip(ip: str) -> dict:
    """Unban an IP address."""
    result = await db[BAN_COLLECTION].update_many(
        {"ip_address": ip, "active": True},
        {"$set": {"active": False, "unbanned_at": datetime.now(timezone.utc).isoformat()}},
    )

    # Clear cache
    if cache_manager.is_available:
        await cache_manager.set(f"ip_ban:{ip}", "clear", ttl=60)

    return {"status": "unbanned", "ip": ip, "modified": result.modified_count}


async def add_to_whitelist(ip: str, added_by: str = "admin", note: str = "") -> dict:
    """Add an IP to the whitelist."""
    doc = {
        "ip_address": ip,
        "added_by": added_by,
        "note": note,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db[WHITELIST_COLLECTION].update_one(
        {"ip_address": ip}, {"$set": doc}, upsert=True,
    )
    # Also unban if currently banned
    await unban_ip(ip)
    return {"status": "whitelisted", "ip": ip}


async def remove_from_whitelist(ip: str) -> dict:
    """Remove an IP from the whitelist."""
    result = await db[WHITELIST_COLLECTION].delete_one({"ip_address": ip})
    return {"status": "removed", "ip": ip, "deleted": result.deleted_count}


async def get_active_bans(limit: int = 50) -> list:
    """Get all currently active bans."""
    now = datetime.now(timezone.utc).isoformat()
    bans = await db[BAN_COLLECTION].find(
        {"active": True, "expires_at": {"$gt": now}},
        {"_id": 0},
    ).sort("created_at", -1).limit(limit).to_list(None)
    return bans


async def get_ban_history(limit: int = 100) -> list:
    """Get all bans (active + expired)."""
    bans = await db[BAN_COLLECTION].find(
        {}, {"_id": 0},
    ).sort("created_at", -1).limit(limit).to_list(None)
    return bans


async def get_whitelist() -> list:
    """Get all whitelisted IPs."""
    wl = await db[WHITELIST_COLLECTION].find(
        {}, {"_id": 0},
    ).sort("created_at", -1).to_list(None)
    return wl


async def check_auto_ban(ip: str, event_type: str):
    """
    Called from check_and_alert(). If violation count exceeds ban threshold,
    automatically ban the IP.
    """
    try:
        settings = await get_ban_settings()
        if not settings.get("auto_ban_enabled"):
            return

        duration = settings.get("ban_duration_hours", 24)
        window_cutoff = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

        if event_type == "failed_login":
            threshold = settings.get("failed_login_ban_threshold", 20)
            count = await db.security_events.count_documents({
                "event_type": "failed_login",
                "ip_address": ip,
                "created_at": {"$gte": window_cutoff},
            })
            if count >= threshold:
                await ban_ip(
                    ip,
                    reason=f"Auto-banned: {count} failed login attempts in 1 hour (threshold: {threshold})",
                    duration_hours=duration,
                    banned_by="auto_ban_system",
                )

        elif event_type == "auth_rate_limited":
            threshold = settings.get("rate_limit_ban_threshold", 10)
            count = await db.security_events.count_documents({
                "event_type": "auth_rate_limited",
                "ip_address": ip,
                "created_at": {"$gte": window_cutoff},
            })
            if count >= threshold:
                await ban_ip(
                    ip,
                    reason=f"Auto-banned: {count} rate limit violations in 1 hour (threshold: {threshold})",
                    duration_hours=duration,
                    banned_by="auto_ban_system",
                )

    except Exception as e:
        logger.error(f"Auto-ban check failed: {e}")
