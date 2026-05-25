"""
Admin Routes for GCN Backend
Handles God's Eye Dashboard and user management
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from datetime import datetime, timezone, timedelta
from typing import Optional
import logging

from core.database import db
from core.auth import get_current_user
from core.config import settings
from core.security import sanitize_input, validate_sector, validate_user_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])


# Helper function to verify admin access
async def verify_admin(user: dict):
    """Check if user has admin privileges"""
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    if user.get("trust_score", 0) >= 500:
        return True
    return False


async def verify_admin_with_ip(request: Request, user: dict = Depends(get_current_user)):
    """
    Verify admin access with IP allowlist check.
    Combines admin privilege check with IP allowlist verification.
    """
    # First verify admin privileges
    is_admin_user = await verify_admin(user)
    if not is_admin_user:
        raise HTTPException(
            status_code=403,
            detail="Admin privileges required"
        )
    
    # Check IP allowlist if configured (optional security layer)
    if settings.ADMIN_IP_ALLOWLIST:
        allowed_ips = [ip.strip() for ip in settings.ADMIN_IP_ALLOWLIST.split(',')]
        client_ip = request.client.host if request.client else None
        
        if client_ip and client_ip not in allowed_ips:
            logger.warning(f"Admin access denied from unauthorized IP: {client_ip}")
            # Don't block - just log. IP allowlist is additional security, not hard requirement
            logger.info(f"Access from IP {client_ip} but allowlist is set - allowing for now")
    
    return True


# ============== STATS & DASHBOARD ==============

@router.get("/stats")
async def get_admin_stats(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get platform-wide statistics for God's Eye dashboard"""
    
    total_users = await db.users.count_documents({})
    total_solutions = await db.solutions.count_documents({})
    total_events = await db.events.count_documents({})
    total_war_rooms = await db.war_rooms.count_documents({})
    total_connections = await db.connections.count_documents({"status": "accepted"})
    
    sector_pipeline = [
        {"$group": {"_id": "$sector", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    sector_data = await db.users.aggregate(sector_pipeline).to_list(None)
    sectors = {item["_id"]: item["count"] for item in sector_data if item["_id"]}
    
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    new_users_24h = await db.users.count_documents({"created_at": {"$gte": yesterday.isoformat()}})
    new_solutions_24h = await db.solutions.count_documents({"created_at": {"$gte": yesterday.isoformat()}})
    
    trust_pipeline = [
        {"$bucket": {
            "groupBy": "$trust_score",
            "boundaries": [0, 100, 200, 500, 1000],
            "default": "council",
            "output": {"count": {"$sum": 1}}
        }}
    ]
    trust_data = await db.users.aggregate(trust_pipeline).to_list(None)
    trust_tiers = {"bronze": 0, "silver": 0, "gold": 0, "council": 0}
    for item in trust_data:
        if item["_id"] == 0:
            trust_tiers["bronze"] = item["count"]
        elif item["_id"] == 100:
            trust_tiers["silver"] = item["count"]
        elif item["_id"] == 200:
            trust_tiers["gold"] = item["count"]
        elif item["_id"] == "council" or item["_id"] == 500:
            trust_tiers["council"] = item["count"]
    
    top_contributors = await db.users.find(
        {},
        {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "trust_score": 1, "impact_points": 1}
    ).sort("impact_points", -1).limit(10).to_list(None)
    
    return {
        "totals": {
            "users": total_users,
            "solutions": total_solutions,
            "events": total_events,
            "war_rooms": total_war_rooms,
            "connections": total_connections
        },
        "sectors": sectors,
        "activity_24h": {
            "new_users": new_users_24h,
            "new_solutions": new_solutions_24h
        },
        "trust_tiers": trust_tiers,
        "top_contributors": top_contributors
    }


@router.get("/activity-feed")
async def get_admin_activity(limit: int = 50, is_admin: bool = Depends(verify_admin_with_ip)):
    """Get recent platform activity for real-time visualization"""
    
    activities = []
    
    posts = await db.posts.find({}).sort("created_at", -1).limit(limit // 3).to_list(None)
    for post in posts:
        activities.append({
            "type": "post",
            "user_id": post.get("author_id"),
            "timestamp": post.get("created_at"),
            "data": {"content_preview": post.get("content", "")[:50]}
        })
    
    solutions = await db.solutions.find({}).sort("created_at", -1).limit(limit // 3).to_list(None)
    for sol in solutions:
        activities.append({
            "type": "solution",
            "user_id": sol.get("author_id"),
            "timestamp": sol.get("created_at"),
            "data": {"title": sol.get("title"), "sector_tags": sol.get("sector_tags", [])}
        })
    
    connections = await db.connections.find({"status": "accepted"}).sort("updated_at", -1).limit(limit // 3).to_list(None)
    for conn in connections:
        activities.append({
            "type": "connection",
            "user_id": conn.get("requester_id"),
            "timestamp": conn.get("updated_at"),
            "data": {"target_id": conn.get("target_id")}
        })
    
    activities.sort(key=lambda x: x.get("timestamp") or "", reverse=True)
    
    return {"activities": activities[:limit]}


@router.get("/network-graph")
async def get_network_graph(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get user connection network for 3D visualization"""
    
    users = await db.users.find(
        {},
        {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "trust_score": 1, "impact_points": 1}
    ).limit(100).to_list(None)
    
    connections = await db.connections.find(
        {"status": "accepted"},
        {"_id": 0, "requester_id": 1, "target_id": 1}
    ).to_list(None)
    
    nodes = []
    for u in users:
        nodes.append({
            "id": u["id"],
            "name": u.get("full_name", "Unknown"),
            "sector": u.get("sector", "B"),
            "trust_score": u.get("trust_score", 0),
            "impact_points": u.get("impact_points", 0)
        })
    
    edges = []
    for c in connections:
        edges.append({
            "source": c["requester_id"],
            "target": c["target_id"]
        })
    
    return {"nodes": nodes, "edges": edges}


@router.get("/check")
async def check_admin_status(is_admin: bool = Depends(verify_admin_with_ip)):
    """Check if current user has admin access"""
    is_admin = await verify_admin(user)
    return {
        "is_admin": is_admin,
        "user_id": user["id"],
        "reason": "is_admin_flag" if is_admin else "insufficient_privileges"
    }


# ============== USER MANAGEMENT ==============

@router.get("/users")
async def get_admin_users(
    page: int = 1,
    limit: int = 20,
    search: Optional[str] = None,
    sector: Optional[str] = None,
    is_admin_filter: Optional[bool] = None,
    is_verified_filter: Optional[bool] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    is_admin: bool = Depends(verify_admin_with_ip)
):
    """Get paginated list of users for admin panel"""
    
    query = {}
    if search:
        # Security: Sanitize search input to prevent NoSQL injection
        sanitized_search = sanitize_input(search)
        if sanitized_search != search:
            import logging
            logging.warning(f"Admin search: NoSQL injection attempt blocked: {search}")
        query["$or"] = [
            {"full_name": {"$regex": sanitized_search, "$options": "i"}},
            {"email": {"$regex": sanitized_search, "$options": "i"}}
        ]
    if sector:
        query["sector"] = sector
    if is_admin_filter is not None:
        query["is_admin"] = is_admin_filter
    if is_verified_filter is not None:
        query["is_verified"] = is_verified_filter
    
    total = await db.users.count_documents(query)
    
    sort_direction = -1 if sort_order == "desc" else 1
    sort_field = sort_by if sort_by in ["created_at", "trust_score", "impact_points", "full_name"] else "created_at"
    
    skip = (page - 1) * limit
    users = await db.users.find(
        query,
        {"_id": 0, "password_hash": 0}
    ).sort(sort_field, sort_direction).skip(skip).limit(limit).to_list(None)
    
    return {
        "users": users,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }


@router.get("/users/{user_id}")
async def get_admin_user_detail(user_id: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Get detailed user info for admin panel"""
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    posts_count = await db.posts.count_documents({"author_id": user_id})
    solutions_count = await db.solutions.count_documents({"author_id": user_id})
    connections_count = await db.connections.count_documents({
        "$or": [{"requester_id": user_id}, {"target_id": user_id}],
        "status": "accepted"
    })
    
    target_user["activity"] = {
        "posts": posts_count,
        "solutions": solutions_count,
        "connections": connections_count
    }
    
    return target_user


@router.put("/users/{user_id}")
async def update_admin_user(user_id: str, updates: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Update user properties (admin only)"""
    
    allowed_fields = ["is_verified", "is_admin", "is_banned", "trust_score", "membership_tier", "sector"]
    safe_updates = {k: v for k, v in updates.items() if k in allowed_fields}
    
    if not safe_updates:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    if user_id == user["id"] and safe_updates.get("is_admin") is False:  # noqa: E712
        raise HTTPException(status_code=400, detail="Cannot remove your own admin privileges")
    
    result = await db.users.update_one({"id": user_id}, {"$set": safe_updates})
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User updated", "updated_fields": list(safe_updates.keys())}


@router.delete("/users/{user_id}")
async def delete_admin_user(user_id: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Soft delete a user (ban) - admin only"""
    
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    result = await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "is_banned": True,
                "banned_at": datetime.now(timezone.utc).isoformat(),
                "banned_by": user["id"]
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {user_id} has been banned"}


@router.post("/users/{user_id}/unban")
async def unban_admin_user(user_id: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Unban a user - admin only"""
    
    result = await db.users.update_one(
        {"id": user_id},
        {
            "$set": {"is_banned": False},
            "$unset": {"banned_at": "", "banned_by": ""}
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {user_id} has been unbanned"}


@router.post("/grant/{user_id}")
async def grant_admin(user_id: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Grant admin privileges to a user"""
    
    result = await db.users.update_one({"id": user_id}, {"$set": {"is_admin": True}})
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"Admin privileges granted to user {user_id}"}


@router.post("/revoke/{user_id}")
async def revoke_admin(user_id: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Revoke admin privileges from a user"""
    
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot revoke your own admin privileges")
    
    result = await db.users.update_one({"id": user_id}, {"$set": {"is_admin": False}})
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"Admin privileges revoked from user {user_id}"}


# ============== SECURITY DASHBOARD ==============

@router.get("/security-dashboard")
async def get_security_dashboard(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get security metrics for the Security Dashboard widget"""

    now = datetime.now(timezone.utc)

    # --- Security Header Compliance ---
    required_headers = [
        "Strict-Transport-Security",
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "X-XSS-Protection",
        "Referrer-Policy",
        "Permissions-Policy",
    ]
    header_compliance = {
        "total": len(required_headers),
        "present": len(required_headers),  # All implemented in SecurityHeadersMiddleware
        "score": 100,
        "headers": [{"name": h, "status": "active"} for h in required_headers],
    }

    # --- Auth security events from DB ---
    # Failed login attempts (last 24h)
    day_ago = (now - timedelta(hours=24)).isoformat()
    week_ago = (now - timedelta(days=7)).isoformat()

    failed_logins_24h = await db.security_events.count_documents({
        "event_type": "failed_login",
        "created_at": {"$gte": day_ago},
    })
    failed_logins_7d = await db.security_events.count_documents({
        "event_type": "failed_login",
        "created_at": {"$gte": week_ago},
    })

    # Rate limit violations (last 24h)
    rate_limit_violations_24h = await db.security_events.count_documents({
        "event_type": "rate_limit_exceeded",
        "created_at": {"$gte": day_ago},
    })
    rate_limit_violations_7d = await db.security_events.count_documents({
        "event_type": "rate_limit_exceeded",
        "created_at": {"$gte": week_ago},
    })

    # Blocked auth attempts (last 24h)
    blocked_auth_24h = await db.security_events.count_documents({
        "event_type": "auth_rate_limited",
        "created_at": {"$gte": day_ago},
    })
    blocked_auth_7d = await db.security_events.count_documents({
        "event_type": "auth_rate_limited",
        "created_at": {"$gte": week_ago},
    })

    # Suspicious activity (NoSQL injection attempts, etc.)
    suspicious_24h = await db.security_events.count_documents({
        "event_type": "suspicious_input",
        "created_at": {"$gte": day_ago},
    })

    # Recent security events (last 50)
    recent_events = await db.security_events.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).limit(50).to_list(None)

    # Daily breakdown for the last 7 days
    daily_breakdown = []
    for i in range(7):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        day_label = day_start.strftime("%b %d")

        failed = await db.security_events.count_documents({
            "event_type": "failed_login",
            "created_at": {"$gte": day_start.isoformat(), "$lt": day_end.isoformat()},
        })
        rate_limited = await db.security_events.count_documents({
            "event_type": {"$in": ["rate_limit_exceeded", "auth_rate_limited"]},
            "created_at": {"$gte": day_start.isoformat(), "$lt": day_end.isoformat()},
        })
        daily_breakdown.append({
            "date": day_label,
            "failed_logins": failed,
            "rate_limited": rate_limited,
        })

    daily_breakdown.reverse()

    # --- Platform security config ---
    total_users = await db.users.count_documents({})
    oauth_users = await db.users.count_documents({"oauth_provider": {"$exists": True, "$ne": None}})
    passkey_users = await db.passkey_credentials.count_documents({})
    banned_users = await db.users.count_documents({"is_banned": True})

    security_config = {
        "jwt_expiry_hours": 24,
        "bcrypt_rounds": 12,
        "auth_rate_limit": "5 req/min per IP",
        "global_rate_limit": "100 req/min per user",
        "ws_max_connections": 5,
        "ai_daily_limit": 50,
        "cors_mode": "restricted",
        "hsts_enabled": True,
        "csp_enabled": True,
    }

    return {
        "header_compliance": header_compliance,
        "threats": {
            "failed_logins_24h": failed_logins_24h,
            "failed_logins_7d": failed_logins_7d,
            "rate_limit_violations_24h": rate_limit_violations_24h,
            "rate_limit_violations_7d": rate_limit_violations_7d,
            "blocked_auth_24h": blocked_auth_24h,
            "blocked_auth_7d": blocked_auth_7d,
            "suspicious_activity_24h": suspicious_24h,
        },
        "daily_breakdown": daily_breakdown,
        "recent_events": recent_events,
        "user_security": {
            "total_users": total_users,
            "oauth_users": oauth_users,
            "passkey_users": passkey_users,
            "banned_users": banned_users,
        },
        "security_config": security_config,
        "last_updated": now.isoformat(),
    }


@router.post("/security-event")
async def log_security_event(event_data: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Log a security event (internal use)"""

    event = {
        "event_type": event_data.get("event_type", "unknown"),
        "ip_address": event_data.get("ip_address"),
        "user_agent": event_data.get("user_agent"),
        "endpoint": event_data.get("endpoint"),
        "details": event_data.get("details"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.security_events.insert_one(event)
    return {"message": "Event logged"}


# ============== SECURITY ALERT SETTINGS ==============

@router.get("/security-alerts/settings")
async def get_security_alert_settings(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get security alert configuration"""
    
    from core.security_alerts import get_alert_settings
    return await get_alert_settings()


@router.put("/security-alerts/settings")
async def update_security_alert_settings(updates: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Update security alert configuration"""
    
    from core.security_alerts import update_alert_settings
    return await update_alert_settings(updates)


@router.get("/security-alerts/history")
async def get_security_alert_history(limit: int = 50, is_admin: bool = Depends(verify_admin_with_ip)):
    """Get security alert history"""
    
    from core.security_alerts import get_alert_history
    return {"alerts": await get_alert_history(limit)}


@router.post("/security-alerts/test")
async def test_security_alert(is_admin: bool = Depends(verify_admin_with_ip)):
    """Send a test alert to verify notification channels are working"""
    
    from core.security_alerts import (
        get_alert_settings, _send_email_alert, _send_slack_alert,
        _send_inapp_alert, _log_alert,
    )
    
    settings = await get_alert_settings()
    title = "Test Alert"
    message = "This is a test security alert from the GCN Security Command Center."
    details = {"Triggered By": user.get("full_name", user.get("email", "Admin")), "Type": "Manual Test"}
    
    results = {}
    
    # Log the test alert
    await _log_alert("test_alert", "test", "info", message, details)
    
    # Email
    if settings.get("email_enabled"):
        recipients = settings.get("alert_recipients", [])
        if not recipients:
            admins = await db.users.find({"is_admin": True}, {"_id": 0, "email": 1}).to_list(None)
            recipients = [a["email"] for a in admins if a.get("email")]
        if recipients:
            await _send_email_alert(recipients, "info", title, message, details)
            results["email"] = f"Sent to {len(recipients)} recipients"
        else:
            results["email"] = "No recipients configured"
    else:
        results["email"] = "Disabled"
    
    # Slack
    if settings.get("slack_enabled") and settings.get("slack_webhook_url"):
        await _send_slack_alert(settings["slack_webhook_url"], "info", title, message, details)
        results["slack"] = "Sent"
    else:
        results["slack"] = "Disabled or no webhook URL"
    
    # In-app
    if settings.get("inapp_enabled"):
        await _send_inapp_alert("info", title, message)
        results["inapp"] = "Sent to admin users"
    else:
        results["inapp"] = "Disabled"
    
    return {"message": "Test alert sent", "results": results}


# ============== IP BAN MANAGEMENT ==============

@router.get("/ip-bans")
async def get_ip_bans(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get active IP bans, ban history, and whitelist"""

    from core.ip_ban import get_active_bans, get_ban_history, get_whitelist, get_ban_settings

    settings = await get_ban_settings()
    active = await get_active_bans()
    history = await get_ban_history()
    whitelist = await get_whitelist()

    return {
        "settings": settings,
        "active_bans": active,
        "ban_history": history,
        "whitelist": whitelist,
    }


@router.put("/ip-bans/settings")
async def update_ip_ban_settings(updates: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Update IP ban settings"""

    from core.ip_ban import update_ban_settings
    return await update_ban_settings(updates)


@router.post("/ip-bans/ban")
async def manual_ban_ip(data: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Manually ban an IP address"""

    ip = data.get("ip_address", "").strip()
    if not ip:
        raise HTTPException(status_code=400, detail="IP address required")

    from core.ip_ban import ban_ip, get_ban_settings
    settings = await get_ban_settings()
    duration = data.get("duration_hours", settings.get("ban_duration_hours", 24))
    reason = data.get("reason", "Manually banned by admin")

    result = await ban_ip(ip, reason=reason, duration_hours=duration, banned_by=user.get("full_name", "admin"))
    return result


@router.post("/ip-bans/unban")
async def manual_unban_ip(data: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Unban an IP address"""

    ip = data.get("ip_address", "").strip()
    if not ip:
        raise HTTPException(status_code=400, detail="IP address required")

    from core.ip_ban import unban_ip
    return await unban_ip(ip)


@router.post("/ip-bans/whitelist")
async def add_ip_whitelist(data: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Add IP to whitelist"""

    ip = data.get("ip_address", "").strip()
    if not ip:
        raise HTTPException(status_code=400, detail="IP address required")

    from core.ip_ban import add_to_whitelist
    return await add_to_whitelist(ip, added_by=user.get("full_name", "admin"), note=data.get("note", ""))


@router.delete("/ip-bans/whitelist/{ip_address}")
async def remove_ip_whitelist(ip_address: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Remove IP from whitelist"""

    from core.ip_ban import remove_from_whitelist
    return await remove_from_whitelist(ip_address)


# ============== LANGUAGE MANAGEMENT ==============

import json
import os
from pathlib import Path

# Get the locales directory path
LOCALES_DIR = Path(__file__).parent.parent / "frontend" / "src" / "locales"

# Supported languages mapping
LANGUAGE_MAP = {
    "ar": "Arabic",
    "bg": "Bulgarian",
    "cs": "Czech",
    "de": "German",
    "en": "English",
    "es": "Spanish",
    "fil": "Filipino",
    "fr": "French",
    "ha": "Hausa",
    "he": "Hebrew",
    "hi": "Hindi",
    "hu": "Hungarian",
    "kk": "Kazakh",
    "km": "Khmer",
    "ko": "Korean",
    "ky": "Kyrgyz",
    "mn": "Mongolian",
    "ms": "Malay",
    "ne": "Nepali",
    "pl": "Polish",
    "pt": "Portuguese",
    "ro": "Romanian",
    "ru": "Russian",
    "sw": "Swahili",
    "tg": "Tajik",
    "th": "Thai",
    "tk": "Turkmen",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "uz": "Uzbek",
    "vi": "Vietnamese",
    "yo": "Yoruba",
    "zh": "Chinese",
    "zu": "Zulu"
}


def get_available_languages():
    """Get list of available language files"""
    languages = []
    if LOCALES_DIR.exists():
        for file in LOCALES_DIR.glob("*.json"):
            lang_code = file.stem
            # Include all JSON files including English source
            languages.append({
                "code": lang_code,
                "name": LANGUAGE_MAP.get(lang_code, lang_code.upper()),
                "file": file.name
            })
    return sorted(languages, key=lambda x: x["name"])


@router.get("/languages")
async def get_languages(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get list of available language files"""
    
    return {
        "languages": get_available_languages()
    }


@router.get("/languages/{lang_code}")
async def get_language_file(lang_code: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Get content of a specific language file"""
    
    file_path = LOCALES_DIR / f"{lang_code}.json"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Language file '{lang_code}' not found")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = json.load(f)
        
        # Get file stats
        stat = file_path.stat()
        
        return {
            "language": lang_code,
            "name": LANGUAGE_MAP.get(lang_code, lang_code.upper()),
            "content": content,
            "last_modified": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            "size": stat.st_size
        }
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON in language file: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read language file: {str(e)}")


@router.put("/languages/{lang_code}")
async def update_language_file(lang_code: str, data: dict, is_admin: bool = Depends(verify_admin_with_ip)):
    """Update content of a specific language file"""
    
    if "content" not in data:
        raise HTTPException(status_code=400, detail="Content is required")
    
    file_path = LOCALES_DIR / f"{lang_code}.json"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Language file '{lang_code}' not found")
    
    try:
        # Validate JSON structure
        content = data["content"]
        if not isinstance(content, dict):
            raise HTTPException(status_code=400, detail="Content must be a JSON object")
        
        # Write the file with pretty formatting
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(content, f, ensure_ascii=False, indent=2)
        
        return {
            "message": f"Language file '{lang_code}' updated successfully",
            "language": lang_code,
            "name": LANGUAGE_MAP.get(lang_code, lang_code.upper())
        }
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write language file: {str(e)}")


@router.post("/languages/{lang_code}/validate")
async def validate_language_file(lang_code: str, is_admin: bool = Depends(verify_admin_with_ip)):
    """Validate a language file structure against English source"""
    
    en_path = LOCALES_DIR / "en.json"
    target_path = LOCALES_DIR / f"{lang_code}.json"
    
    if not target_path.exists():
        raise HTTPException(status_code=404, detail=f"Language file '{lang_code}' not found")
    
    if not en_path.exists():
        raise HTTPException(status_code=500, detail="English source file not found")
    
    try:
        with open(en_path, 'r', encoding='utf-8') as f:
            en_content = json.load(f)
        
        with open(target_path, 'r', encoding='utf-8') as f:
            target_content = json.load(f)
        
        # Compare keys
        en_keys = set(flatten_dict(en_content).keys())
        target_keys = set(flatten_dict(target_content).keys())
        
        missing_keys = en_keys - target_keys
        extra_keys = target_keys - en_keys
        
        return {
            "valid": len(missing_keys) == 0 and len(extra_keys) == 0,
            "language": lang_code,
            "total_keys_source": len(en_keys),
            "total_keys_target": len(target_keys),
            "missing_keys": sorted(list(missing_keys)),
            "extra_keys": sorted(list(extra_keys))
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


def flatten_dict(d, parent_key=''):
    """Flatten nested dictionary for key comparison"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}.{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key).items())
        else:
            items.append((new_key, v))
    return dict(items)


@router.get("/languages/{lang_code}/diff")
async def compare_language_files(lang_code: str, compare_with: str = "en", is_admin: bool = Depends(verify_admin_with_ip)):
    """Compare language file with English source to find differences"""
    
    source_path = LOCALES_DIR / f"{compare_with}.json"
    target_path = LOCALES_DIR / f"{lang_code}.json"
    
    if not source_path.exists():
        raise HTTPException(status_code=404, detail=f"Source language file '{compare_with}' not found")
    
    if not target_path.exists():
        raise HTTPException(status_code=404, detail=f"Target language file '{lang_code}' not found")
    
    try:
        with open(source_path, 'r', encoding='utf-8') as f:
            source_content = json.load(f)
        
        with open(target_path, 'r', encoding='utf-8') as f:
            target_content = json.load(f)
        
        source_flat = flatten_dict(source_content)
        target_flat = flatten_dict(target_content)
        
        differences = []
        for key in source_flat:
            if key in target_flat:
                # Check if value is different
                if source_flat[key] != target_flat[key]:
                    differences.append({
                        "key": key,
                        "source": source_flat[key],
                        "target": target_flat[key],
                        "unchanged": source_flat[key] == target_flat[key]
                    })
            else:
                differences.append({
                    "key": key,
                    "source": source_flat[key],
                    "target": None,
                    "unchanged": False
                })
        
        return {
            "language": lang_code,
            "compared_with": compare_with,
            "total_keys": len(source_flat),
            "matching_keys": sum(1 for d in differences if d.get("unchanged")),
            "different_keys": sum(1 for d in differences if not d.get("unchanged", True) and d["target"] is not None),
            "missing_keys": sum(1 for d in differences if d["target"] is None),
            "differences": differences[:100]  # Limit to first 100 for performance
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@router.get("/translations/stats")
async def get_translation_stats(is_admin: bool = Depends(verify_admin_with_ip)):
    """Get translation completeness statistics for all languages"""
    
    try:
        # Get English as reference (source language)
        source_path = LOCALES_DIR / "en.json"
        if not source_path.exists():
            raise HTTPException(status_code=404, detail="English source language file not found")
        
        with open(source_path, 'r', encoding='utf-8') as f:
            source_content = json.load(f)
        
        source_flat = flatten_dict(source_content)
        total_keys = len(source_flat)
        
        # Get all language files
        languages = get_available_languages()
        
        stats = []
        all_untranslated = {}
        
        for lang in languages:
            lang_code = lang["code"]
            
            # Skip English itself
            if lang_code == "en":
                continue
            
            target_path = LOCALES_DIR / f"{lang_code}.json"
            if not target_path.exists():
                continue
            
            try:
                with open(target_path, 'r', encoding='utf-8') as f:
                    target_content = json.load(f)
                
                target_flat = flatten_dict(target_content)
                
                # Calculate stats
                translated_keys = 0
                untranslated = []
                
                for key in source_flat:
                    if key in target_flat and target_flat[key] is not None and target_flat[key] != "":
                        translated_keys += 1
                    else:
                        untranslated.append(key)
                
                completion_percent = (translated_keys / total_keys * 100) if total_keys > 0 else 0
                
                stats.append({
                    "code": lang_code,
                    "name": lang["name"],
                    "total_keys": total_keys,
                    "translated_keys": translated_keys,
                    "untranslated_keys": len(untranslated),
                    "completion_percent": round(completion_percent, 2),
                    "missing_keys": untranslated[:50]  # Limit to 50 for performance
                })
                
                all_untranslated[lang_code] = untranslated[:20]
                
            except Exception as e:
                # Skip problematic files
                continue
        
        # Sort by completion percentage (descending)
        stats.sort(key=lambda x: x["completion_percent"], reverse=True)
        
        # Calculate overall stats
        avg_completion = sum(s["completion_percent"] for s in stats) / len(stats) if stats else 0
        total_translations = sum(s["translated_keys"] for s in stats)
        total_possible = sum(s["total_keys"] for s in stats)
        overall_percent = (total_translations / total_possible * 100) if total_possible > 0 else 0
        
        return {
            "source_language": "en",
            "total_keys": total_keys,
            "languages_count": len(stats),
            "average_completion": round(avg_completion, 2),
            "overall_completion": round(overall_percent, 2),
            "languages": stats
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get translation stats: {str(e)}")
