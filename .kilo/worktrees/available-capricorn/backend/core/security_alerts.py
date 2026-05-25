"""
Security Alert Engine for GCN
Monitors security events and triggers email/Slack/in-app alerts when thresholds are exceeded.
"""
import os
import logging
import asyncio
import uuid
import httpx
from datetime import datetime, timezone, timedelta

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)

# Default alert settings
DEFAULT_ALERT_SETTINGS = {
    "email_enabled": True,
    "slack_enabled": False,
    "inapp_enabled": True,
    "slack_webhook_url": "",
    "alert_recipients": [],  # admin emails auto-populated
    "thresholds": {
        "failed_logins_per_ip": 10,       # failures from single IP in window
        "failed_logins_global": 25,        # total failures in window
        "rate_limit_violations": 5,        # rate limit hits from single IP
        "auth_blocked": 3,                 # auth blocks in window
    },
    "window_minutes": 15,                  # rolling window for threshold checks
    "cooldown_minutes": 30,                # min time between duplicate alerts
}

ALERT_COLLECTION = "security_alert_settings"
ALERT_LOG_COLLECTION = "security_alert_log"


async def get_alert_settings() -> dict:
    """Get current alert settings from DB, or create defaults."""
    doc = await db[ALERT_COLLECTION].find_one({"_id": "global"}, {"_id": 0})
    if doc:
        return doc
    # Initialize defaults
    settings = {**DEFAULT_ALERT_SETTINGS, "_id": "global"}
    try:
        await db[ALERT_COLLECTION].insert_one(settings)
    except Exception:
        pass
    return {k: v for k, v in settings.items() if k != "_id"}


async def update_alert_settings(updates: dict) -> dict:
    """Update alert settings."""
    allowed_keys = {
        "email_enabled", "slack_enabled", "inapp_enabled",
        "slack_webhook_url", "alert_recipients", "thresholds",
        "window_minutes", "cooldown_minutes",
    }
    filtered = {k: v for k, v in updates.items() if k in allowed_keys}
    await db[ALERT_COLLECTION].update_one(
        {"_id": "global"},
        {"$set": filtered},
        upsert=True,
    )
    return await get_alert_settings()


async def _is_in_cooldown(alert_key: str, cooldown_minutes: int) -> bool:
    """Check if an alert of this type was recently sent (prevents alert fatigue)."""
    # Try Redis first
    if cache_manager.is_available:
        cached = await cache_manager.get(f"alert_cooldown:{alert_key}")
        if cached:
            return True
    # Fallback to DB
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=cooldown_minutes)).isoformat()
    recent = await db[ALERT_LOG_COLLECTION].find_one({
        "alert_key": alert_key,
        "created_at": {"$gte": cutoff},
    })
    return recent is not None


async def _set_cooldown(alert_key: str, cooldown_minutes: int):
    """Set cooldown for an alert type."""
    if cache_manager.is_available:
        await cache_manager.set(f"alert_cooldown:{alert_key}", "1", ttl=cooldown_minutes * 60)


async def _log_alert(alert_key: str, alert_type: str, severity: str, message: str, details: dict):
    """Log an alert to the database."""
    doc = {
        "id": str(uuid.uuid4()),
        "alert_key": alert_key,
        "alert_type": alert_type,
        "severity": severity,
        "message": message,
        "details": details,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db[ALERT_LOG_COLLECTION].insert_one(doc)
    return doc


async def _send_email_alert(recipients: list, severity: str, title: str, message: str, details: dict):
    """Send email alert to admin recipients via Resend."""
    try:
        from core.email_service import send_email

        detail_rows = "".join(
            f'<tr><td style="padding:6px 12px;color:#94a3b8;font-size:13px;">{k}</td>'
            f'<td style="padding:6px 12px;color:#e2e8f0;font-size:13px;font-weight:500;">{v}</td></tr>'
            for k, v in details.items()
        )
        severity_color = {"critical": "#ef4444", "warning": "#f59e0b", "info": "#3b82f6"}.get(severity, "#94a3b8")

        html = f"""<!DOCTYPE html><html><body style="margin:0;padding:0;font-family:'Segoe UI',sans-serif;background:#0f172a;">
<table width="100%" cellpadding="0" cellspacing="0" style="padding:30px 20px;">
<tr><td align="center">
<table width="560" cellpadding="0" cellspacing="0" style="background:#1e293b;border-radius:12px;overflow:hidden;border:1px solid #334155;">
<tr><td style="background:linear-gradient(135deg,#1e3a5f,#0f172a);padding:24px;text-align:center;">
<h1 style="color:#d4af37;margin:0;font-size:22px;">GCN Security Alert</h1>
</td></tr>
<tr><td style="padding:24px;">
<div style="display:inline-block;background:{severity_color}22;border:1px solid {severity_color}44;color:{severity_color};padding:6px 16px;border-radius:20px;font-size:12px;font-weight:600;text-transform:uppercase;margin-bottom:16px;">{severity}</div>
<h2 style="color:#f1f5f9;margin:12px 0 8px;font-size:18px;">{title}</h2>
<p style="color:#94a3b8;font-size:14px;line-height:1.6;margin:0 0 20px;">{message}</p>
<table width="100%" style="background:#0f172a;border-radius:8px;overflow:hidden;">
{detail_rows}
</table>
<p style="color:#64748b;font-size:11px;margin:20px 0 0;text-align:center;">
Sent by GCN Security Command Center &bull; {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
</p>
</td></tr></table></td></tr></table></body></html>"""

        for email in recipients:
            await send_email(email, f"[GCN {severity.upper()}] {title}", html)
        logger.info(f"Security alert email sent to {len(recipients)} recipients")
    except Exception as e:
        logger.error(f"Failed to send security alert email: {e}")


async def _send_slack_alert(webhook_url: str, severity: str, title: str, message: str, details: dict):
    """Send alert to Slack via webhook."""
    if not webhook_url:
        return
    try:
        color = {"critical": "#ef4444", "warning": "#f59e0b", "info": "#3b82f6"}.get(severity, "#94a3b8")
        fields = [{"title": k, "value": str(v), "short": True} for k, v in details.items()]

        payload = {
            "attachments": [{
                "color": color,
                "title": f":shield: GCN Security Alert - {title}",
                "text": message,
                "fields": fields,
                "footer": "GCN Security Command Center",
                "ts": int(datetime.now(timezone.utc).timestamp()),
            }]
        }
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(webhook_url, json=payload)
            if resp.status_code == 200:
                logger.info("Slack security alert sent")
            else:
                logger.warning(f"Slack webhook returned {resp.status_code}")
    except Exception as e:
        logger.error(f"Failed to send Slack alert: {e}")


async def _send_inapp_alert(severity: str, title: str, message: str):
    """Send in-app notification to all admin users."""
    try:
        from core.notifications import create_notification

        admins = await db.users.find({"is_admin": True}, {"_id": 0, "id": 1}).to_list(None)
        for admin in admins:
            await create_notification(
                user_id=admin["id"],
                notif_type="security_alert",
                title=f"[{severity.upper()}] {title}",
                message=message,
                link="/admin?tab=security",
            )
        logger.info(f"In-app security alert sent to {len(admins)} admins")
    except Exception as e:
        logger.error(f"Failed to send in-app alert: {e}")


async def check_and_alert(event_type: str, ip_address: str = None):
    """
    Main entry point: called after a security event is logged.
    Checks thresholds and fires alerts if exceeded.
    """
    try:
        settings = await get_alert_settings()
        window = settings.get("window_minutes", 15)
        cooldown = settings.get("cooldown_minutes", 30)
        thresholds = settings.get("thresholds", DEFAULT_ALERT_SETTINGS["thresholds"])
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=window)).isoformat()

        alerts_to_fire = []

        # --- Check per-IP failed logins ---
        if event_type == "failed_login" and ip_address:
            threshold = thresholds.get("failed_logins_per_ip", 10)
            count = await db.security_events.count_documents({
                "event_type": "failed_login",
                "ip_address": ip_address,
                "created_at": {"$gte": cutoff},
            })
            if count >= threshold:
                alert_key = f"failed_login_ip:{ip_address}"
                if not await _is_in_cooldown(alert_key, cooldown):
                    alerts_to_fire.append({
                        "alert_key": alert_key,
                        "alert_type": "failed_login_ip",
                        "severity": "critical",
                        "title": f"Brute Force Detected from {ip_address}",
                        "message": f"{count} failed login attempts from IP {ip_address} in the last {window} minutes. This may indicate a brute-force attack.",
                        "details": {
                            "IP Address": ip_address,
                            "Failed Attempts": count,
                            "Threshold": threshold,
                            "Time Window": f"{window} minutes",
                        },
                    })

        # --- Check global failed logins ---
        if event_type == "failed_login":
            threshold = thresholds.get("failed_logins_global", 25)
            count = await db.security_events.count_documents({
                "event_type": "failed_login",
                "created_at": {"$gte": cutoff},
            })
            if count >= threshold:
                alert_key = "failed_login_global"
                if not await _is_in_cooldown(alert_key, cooldown):
                    alerts_to_fire.append({
                        "alert_key": alert_key,
                        "alert_type": "failed_login_global",
                        "severity": "warning",
                        "title": "High Volume of Failed Logins",
                        "message": f"{count} failed login attempts globally in the last {window} minutes.",
                        "details": {
                            "Total Failures": count,
                            "Threshold": threshold,
                            "Time Window": f"{window} minutes",
                        },
                    })

        # --- Check rate limit violations ---
        if event_type == "auth_rate_limited" and ip_address:
            threshold = thresholds.get("rate_limit_violations", 5)
            count = await db.security_events.count_documents({
                "event_type": "auth_rate_limited",
                "ip_address": ip_address,
                "created_at": {"$gte": cutoff},
            })
            if count >= threshold:
                alert_key = f"rate_limit_ip:{ip_address}"
                if not await _is_in_cooldown(alert_key, cooldown):
                    alerts_to_fire.append({
                        "alert_key": alert_key,
                        "alert_type": "rate_limit_ip",
                        "severity": "critical",
                        "title": f"Persistent Rate Limit Abuse from {ip_address}",
                        "message": f"IP {ip_address} has been rate-limited {count} times in the last {window} minutes.",
                        "details": {
                            "IP Address": ip_address,
                            "Violations": count,
                            "Threshold": threshold,
                            "Time Window": f"{window} minutes",
                        },
                    })

        # --- Fire all alerts ---
        for alert in alerts_to_fire:
            await _log_alert(
                alert["alert_key"], alert["alert_type"],
                alert["severity"], alert["message"], alert["details"],
            )
            await _set_cooldown(alert["alert_key"], cooldown)

            # Get admin email recipients
            recipients = settings.get("alert_recipients", [])
            if not recipients:
                admins = await db.users.find(
                    {"is_admin": True}, {"_id": 0, "email": 1}
                ).to_list(None)
                recipients = [a["email"] for a in admins if a.get("email")]

            tasks = []
            if settings.get("email_enabled") and recipients:
                tasks.append(_send_email_alert(
                    recipients, alert["severity"], alert["title"],
                    alert["message"], alert["details"],
                ))
            if settings.get("slack_enabled") and settings.get("slack_webhook_url"):
                tasks.append(_send_slack_alert(
                    settings["slack_webhook_url"], alert["severity"],
                    alert["title"], alert["message"], alert["details"],
                ))
            if settings.get("inapp_enabled"):
                tasks.append(_send_inapp_alert(
                    alert["severity"], alert["title"], alert["message"],
                ))

            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

            logger.warning(f"SECURITY ALERT [{alert['severity']}]: {alert['title']}")

        # --- After processing alerts, check auto-ban ---
        if ip_address and event_type in ("failed_login", "auth_rate_limited"):
            from core.ip_ban import check_auto_ban
            await check_auto_ban(ip_address, event_type)

    except Exception as e:
        logger.error(f"Security alert check failed: {e}")


async def get_alert_history(limit: int = 50) -> list:
    """Get recent alert history."""
    alerts = await db[ALERT_LOG_COLLECTION].find(
        {}, {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(None)
    return alerts
