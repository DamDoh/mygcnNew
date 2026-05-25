"""
Comprehensive Audit Logging for GCN
Tracks all security-relevant actions and data changes
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from core.database import db

logger = logging.getLogger(__name__)

AUDIT_COLLECTION = "audit_log"

class AuditLogger:
    """Centralized audit logging system"""

    @staticmethod
    async def log(
        action: str,
        user_id: str = None,
        resource_type: str = None,
        resource_id: str = None,
        details: Dict[str, Any] = None,
        ip_address: str = None,
        user_agent: str = None,
        severity: str = "info"
    ):
        """Log an audit event"""
        try:
            audit_entry = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": action,
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "details": details or {},
                "ip_address": ip_address,
                "user_agent": user_agent,
                "severity": severity
            }

            await db[AUDIT_COLLECTION].insert_one(audit_entry)

            # Log to application logger as well
            log_level = {
                "critical": logging.CRITICAL,
                "error": logging.ERROR,
                "warning": logging.WARNING,
                "info": logging.INFO,
                "debug": logging.DEBUG
            }.get(severity, logging.INFO)

            logger.log(log_level, f"AUDIT: {action} - User: {user_id} - Resource: {resource_type}/{resource_id}")

        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")

    @staticmethod
    async def log_auth_event(
        event_type: str,
        user_id: str = None,
        ip_address: str = None,
        user_agent: str = None,
        details: Dict[str, Any] = None
    ):
        """Log authentication events"""
        await AuditLogger.log(
            action=f"auth.{event_type}",
            user_id=user_id,
            resource_type="auth",
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            severity="warning" if event_type in ["failed_login", "suspicious_activity"] else "info"
        )

    @staticmethod
    async def log_data_access(
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        ip_address: str = None,
        details: Dict[str, Any] = None
    ):
        """Log data access events (GDPR compliance)"""
        await AuditLogger.log(
            action=f"data.{action}",
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
            severity="info"
        )

    @staticmethod
    async def log_admin_action(
        admin_id: str,
        action: str,
        target_type: str = None,
        target_id: str = None,
        ip_address: str = None,
        details: Dict[str, Any] = None
    ):
        """Log admin actions"""
        await AuditLogger.log(
            action=f"admin.{action}",
            user_id=admin_id,
            resource_type=target_type,
            resource_id=target_id,
            details=details,
            ip_address=ip_address,
            severity="warning"
        )

    @staticmethod
    async def log_security_event(
        event_type: str,
        user_id: str = None,
        ip_address: str = None,
        details: Dict[str, Any] = None
    ):
        """Log security events"""
        await AuditLogger.log(
            action=f"security.{event_type}",
            user_id=user_id,
            resource_type="security",
            details=details,
            ip_address=ip_address,
            severity="critical" if event_type in ["breach_attempt", "data_exposure"] else "warning"
        )

    @staticmethod
    async def get_audit_logs(
        user_id: str = None,
        action: str = None,
        resource_type: str = None,
        start_date: str = None,
        end_date: str = None,
        limit: int = 100
    ) -> list:
        """Retrieve audit logs with filtering"""
        query = {}

        if user_id:
            query["user_id"] = user_id
        if action:
            query["action"] = {"$regex": f"^{action}", "$options": "i"}
        if resource_type:
            query["resource_type"] = resource_type
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            if "timestamp" in query:
                query["timestamp"]["$lte"] = end_date
            else:
                query["timestamp"] = {"$lte": end_date}

        return await db[AUDIT_COLLECTION].find(query).sort("timestamp", -1).limit(limit).to_list(None)


# Global audit logger instance
audit_logger = AuditLogger()