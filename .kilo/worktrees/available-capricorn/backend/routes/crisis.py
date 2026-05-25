"""
Crisis Management System
Handles crisis flagging, resources, audit logging, and moderator tools
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import List, Optional
from datetime import datetime, timezone
import uuid
from bson import ObjectId

from core.auth import get_current_user, get_current_moderator
from core.database import db
from core.rbac import has_permission
from core.realtime_manager import realtime_manager
from core.email_service import send_email
from models.schemas import (
    CrisisFlagCreate,
    CrisisFlagUpdate,
    CrisisFlagResponse,
    CrisisResourceCreate,
    CrisisResourceResponse,
    CrisisAuditLogCreate,
    CrisisAuditLogResponse,
    CrisisPlaybookCreate,
    CrisisPlaybookResponse,
    CrisisDashboardStats,
)

router = APIRouter(prefix="/crisis", tags=["Crisis Management"])

# ============== CRISIS FLAGGING ==============

@router.post("/flag", response_model=CrisisFlagResponse)
async def flag_content(
    flag_data: CrisisFlagCreate,
    current_user: dict = Depends(get_current_user),
    request: Request = None
):
    """
    Flag content for crisis review
    Reasons: self_harm, suicide, abuse, trafficking, other
    """
    # Validate content exists
    collection = db[flag_data.content_type + "s"]  # posts, comments, profiles, messages
    content = await collection.find_one({"id": flag_data.content_id})
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check if already flagged by this user
    existing = await db.crisis_flags.find_one({
        "content_type": flag_data.content_type,
        "content_id": flag_data.content_id,
        "flagged_by": current_user["id"],
        "status": {"$in": ["pending", "reviewing"]}
    })
    if existing:
        raise HTTPException(status_code=400, detail="You have already flagged this content")
    
    # Create crisis flag
    flag_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    flag_doc = {
        "id": flag_id,
        "content_type": flag_data.content_type,
        "content_id": flag_data.content_id,
        "flagged_by": current_user["id"],
        "reason": flag_data.reason,
        "severity": flag_data.severity,
        "status": "pending",
        "notes": flag_data.note,
        "moderator_id": None,
        "created_at": now,
        "updated_at": now,
        "resolved_at": None,
        "ip_address": request.client.host if request else None,
    }
    
    await db.crisis_flags.insert_one(flag_doc)
    
    # Log audit
    await log_crisis_audit(
        crisis_flag_id=flag_id,
        action="flagged",
        actor_id=current_user["id"],
        actor_type="user",
        details={"reason": flag_data.reason, "severity": flag_data.severity},
        ip_address=request.client.hot if request else None,
    )
    
    # Send real-time alert to moderators
    await realtime_manager.send_to_role(
        role="moderator",
        event="CRISIS_FLAG_CREATED",
        data={
            "flag_id": flag_id,
            "content_type": flag_data.content_type,
            "reason": flag_data.reason,
            "severity": flag_data.severity,
            "flagged_by": current_user["full_name"],
            "created_at": now,
        }
    )
    
    # Create notification for all moderators
    await create_notification_for_role(
        role="moderator",
        notif_type="crisis_flag",
        title="Crisis Flag Requires Review",
        message=f"New {flag_data.severity} severity flag: {flag_data.reason}",
        link=f"/moderate/crisis/{flag_id}",
        related_id=flag_id
    )
    
    # Check for auto-escalation based on playbook
    await check_auto_escalation(flag_data.reason, flag_data.severity)
    
    return CrisisFlagResponse(**flag_doc)


@router.get("/flags", response_model=List[CrisisFlagResponse])
async def get_crisis_flags(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    reason: Optional[str] = None,
    content_type: Optional[str] = None,
    limit: int = 50,
    skip: int = 0,
    current_user: dict = Depends(get_current_moderator)
):
    """Get crisis flags (moderators only)"""
    query = {}
    
    if status:
        query["status"] = status
    if severity:
        query["severity"] = severity
    if reason:
        query["reason"] = reason
    if content_type:
        query["content_type"] = content_type
    
    flags = await db.crisis_flags.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return [CrisisFlagResponse(**flag) for flag in flags]


@router.get("/flags/{flag_id}", response_model=CrisisFlagResponse)
async def get_crisis_flag(
    flag_id: str,
    current_user: dict = Depends(get_current_moderator)
):
    """Get a specific crisis flag"""
    flag = await db.crisis_flags.find_one({"id": flag_id})
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    
    return CrisisFlagResponse(**flag)


@router.put("/flags/{flag_id}", response_model=CrisisFlagResponse)
async def update_crisis_flag(
    flag_id: str,
    update_data: CrisisFlagUpdate,
    current_user: dict = Depends(get_current_moderator),
    request: Request = None
):
    """Update crisis flag status (moderator action)"""
    flag = await db.crisis_flags.find_one({"id": flag_id})
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    
    update_doc = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if update_data.status:
        update_doc["status"] = update_data.status
        if update_data.status in ["resolved", "dismissed"]:
            update_doc["resolved_at"] = datetime.now(timezone.utc).isoformat()
    
    if update_data.moderator_id:
        update_doc["moderator_id"] = update_data.moderator_id
    
    if update_data.notes:
        update_doc["notes"] = update_data.notes
    
    await db.crisis_flags.update_one(
        {"id": flag_id},
        {"$set": update_doc}
    )
    
    # Log audit
    await log_crisis_audit(
        crisis_flag_id=flag_id,
        action=update_data.status or "updated",
        actor_id=current_user["id"],
        actor_type="moderator",
        details=update_doc,
        ip_address=request.client.host if request else None,
    )
    
    # Send notification to flagger if resolved
    if update_data.status in ["resolved", "dismissed"]:
        await create_notification(
            user_id=flag["flagged_by"],
            notif_type="crisis_flag_update",
            title="Crisis Flag Updated",
            message=f"Your crisis flag has been {update_data.status}",
            link="/crisis/my-flags",
            related_id=flag_id
        )
    
    updated_flag = await db.crisis_flags.find_one({"id": flag_id})
    return CrisisFlagResponse(**updated_flag)


@router.get("/my-flags", response_model=List[CrisisFlagResponse])
async def get_my_crisis_flags(
    current_user: dict = Depends(get_current_user)
):
    """Get current user's crisis flag history"""
    flags = await db.crisis_flags.find(
        {"flagged_by": current_user["id"]}
    ).sort("created_at", -1).to_list(100)
    
    return [CrisisFlagResponse(**flag) for flag in flags]


@router.delete("/flags/{flag_id}")
async def dismiss_crisis_flag(
    flag_id: str,
    current_user: dict = Depends(get_current_user)
):
    """User dismisses their own crisis flag"""
    flag = await db.crisis_flags.find_one({
        "id": flag_id,
        "flagged_by": current_user["id"]
    })
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    
    await db.crisis_flags.update_one(
        {"id": flag_id},
        {"$set": {"status": "dismissed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Flag dismissed"}


# ============== CRISIS RESOURCES ==============

@router.get("/resources", response_model=List[CrisisResourceResponse])
async def get_crisis_resources(
    country_code: Optional[str] = None
):
    """
    Get crisis resources for a country
    If no country specified, returns all active resources
    """
    query = {"is_active": True}
    if country_code:
        query["country_code"] = country_code.upper()
    
    resources = await db.crisis_resources.find(query).to_list(100)
    return [CrisisResourceResponse(**r) for r in resources]


@router.get("/resources/countries", response_model=List[dict])
async def get_supported_countries():
    """Get list of countries with crisis resources"""
    countries = await db.crisis_resources.find(
        {"is_active": True},
        {"country_code": 1, "country_name": 1, "_id": 0}
    ).to_list(100)
    
    return countries


@router.get("/resources/{resource_id}", response_model=CrisisResourceResponse)
async def get_crisis_resource(
    resource_id: str
):
    """Get a specific crisis resource"""
    resource = await db.crisis_resources.find_one({"id": resource_id})
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    return CrisisResourceResponse(**resource)


# Admin: Create/update crisis resources
@router.post("/resources", response_model=CrisisResourceResponse)
async def create_crisis_resource(
    resource_data: CrisisResourceCreate,
    current_user: dict = Depends(has_permission("manage_crisis_resources"))
):
    """Create crisis resources for a country (admin only)"""
    # Check if exists
    existing = await db.crisis_resources.find_one({"country_code": resource_data.country_code})
    if existing:
        raise HTTPException(status_code=400, detail="Resources already exist for this country")
    
    resource_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    resource_doc = {
        "id": resource_id,
        "country_code": resource_data.country_code.upper(),
        "country_name": resource_data.country_name,
        "helplines": [h.dict() for h in resource_data.helplines],
        "text_lines": [t.dict() for t in resource_data.text_lines],
        "chat_lines": [c.dict() for c in resource_data.chat_lines],
        "is_active": resource_data.is_active,
        "created_at": now,
        "updated_at": now,
    }
    
    await db.crisis_resources.insert_one(resource_doc)
    return CrisisResourceResponse(**resource_doc)


# ============== CRISIS AUDIT ==============

@router.get("/audit", response_model=List[CrisisAuditLogResponse])
async def get_crisis_audit_log(
    crisis_flag_id: Optional[str] = None,
    action: Optional[str] = None,
    actor_type: Optional[str] = None,
    limit: int = 100,
    skip: int = 0,
    current_user: dict = Depends(has_permission("view_crisis_audit"))
):
    """Get crisis audit log (admin only)"""
    query = {}
    if crisis_flag_id:
        query["crisis_flag_id"] = crisis_flag_id
    if action:
        query["action"] = action
    if actor_type:
        query["actor_type"] = actor_type
    
    logs = await db.crisis_audit_logs.find(query).sort("timestamp", -1).skip(skip).limit(limit).to_list(limit)
    return [CrisisAuditLogResponse(**log) for log in logs]


@router.get("/audit/{flag_id}", response_model=List[CrisisAuditLogResponse])
async def get_flag_audit_trail(
    flag_id: str,
    current_user: dict = Depends(has_permission("view_crisis_audit"))
):
    """Get audit trail for a specific crisis flag"""
    logs = await db.crisis_audit_logs.find(
        {"crisis_flag_id": flag_id}
    ).sort("timestamp", 1).to_list(100)
    
    return [CrisisAuditLogResponse(**log) for log in logs]


# ============== MODERATOR TOOLS ==============

@router.post("/escalate/{flag_id}")
async def escalate_crisis_flag(
    flag_id: str,
    reason: str,
    current_user: dict = Depends(get_current_moderator),
    request: Request = None
):
    """Escalate a crisis flag to senior moderators/admins"""
    flag = await db.crisis_flags.find_one({"id": flag_id})
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    
    # Update flag
    await db.crisis_flags.update_one(
        {"id": flag_id},
        {"$set": {
            "status": "escalated",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Log audit
    await log_crisis_audit(
        crisis_flag_id=flag_id,
        action="escalated",
        actor_id=current_user["id"],
        actor_type="moderator",
        details={"reason": reason},
        ip_address=request.client.host if request else None,
    )
    
    # Send to senior moderators and admins
    await realtime_manager.send_to_role(
        role="senior_moderator",
        event="CRISIS_FLAG_ESCALATED",
        data={
            "flag_id": flag_id,
            "reason": flag["reason"],
            "severity": flag["severity"],
            "escalated_by": current_user["full_name"],
            "escalation_reason": reason,
        }
    )
    
    await create_notification_for_role(
        role="admin",
        notif_type="crisis_escalated",
        title="Crisis Flag Escalated",
        message=f"Flag {flag_id} has been escalated",
        link=f"/moderate/crisis/{flag_id}",
        related_id=flag_id
    )
    
    return {"message": "Flag escalated"}


@router.post("/assign/{flag_id}")
async def assign_crisis_flag(
    flag_id: str,
    moderator_id: str,
    current_user: dict = Depends(get_current_moderator)
):
    """Assign a crisis flag to a specific moderator"""
    # Verify target moderator exists
    moderator = await db.users.find_one({"id": moderator_id})
    if not moderator or "moderator" not in moderator.get("roles", []):
        raise HTTPException(status_code=404, detail="Moderator not found")
    
    await db.crisis_flags.update_one(
        {"id": flag_id},
        {"$set": {
            "moderator_id": moderator_id,
            "status": "reviewing",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Log audit
    await log_crisis_audit(
        crisis_flag_id=flag_id,
        action="assigned",
        actor_id=current_user["id"],
        actor_type="moderator",
        details={"assigned_to": moderator_id},
    )
    
    # Notify assigned moderator
    await create_notification(
        user_id=moderator_id,
        notif_type="crisis_assigned",
        title="Crisis Flag Assigned",
        message=f"You have been assigned to review a crisis flag",
        link=f"/moderate/crisis/{flag_id}",
        related_id=flag_id
    )
    
    return {"message": "Flag assigned"}


@router.get("/dashboard", response_model=CrisisDashboardStats)
async def get_crisis_dashboard(
    current_user: dict = Depends(get_current_moderator)
):
    """Get crisis dashboard statistics for moderators"""
    # Count pending flags
    pending = await db.crisis_flags.count_documents({"status": "pending"})
    
    # Count high severity
    high_severity = await db.crisis_flags.count_documents({
        "status": {"$in": ["pending", "reviewing"]},
        "severity": {"$in": ["high", "critical"]}
    })
    
    # Count resolved today
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    resolved_today = await db.crisis_flags.count_documents({
        "status": {"$in": ["resolved", "dismissed"]},
        "resolved_at": {"$gte": today_start.isoformat()}
    })
    
    # Flags by reason
    reason_pipeline = [
        {"$match": {"status": {"$in": ["pending", "reviewing"]}}},
        {"$group": {"_id": "$reason", "count": {"$sum": 1}}}
    ]
    reason_counts = await db.crisis_flags.aggregate(reason_pipeline).to_list(100)
    flags_by_reason = {r["_id"]: r["count"] for r in reason_counts}
    
    # Flags by severity
    severity_pipeline = [
        {"$match": {"status": {"$in": ["pending", "reviewing"]}}},
        {"$group": {"_id": "$severity", "count": {"$sum": 1}}}
    ]
    severity_counts = await db.crisis_flags.aggregate(severity_pipeline).to_list(100)
    flags_by_severity = {s["_id"]: s["count"] for s in severity_counts}
    
    return CrisisDashboardStats(
        pending_flags=pending,
        high_severity_count=high_severity,
        resolved_today=resolved_today,
        flags_by_reason=flags_by_reason,
        flags_by_severity=flags_by_severity,
    )


# ============== PLAYBOOKS ==============

@router.get("/playbooks", response_model=List[CrisisPlaybookResponse])
async def get_crisis_playbooks(
    reason: Optional[str] = None,
    current_user: dict = Depends(get_current_moderator)
):
    """Get crisis playbooks (moderator guide)"""
    query = {"is_active": True}
    if reason:
        query["trigger_reason"] = reason
    
    playbooks = await db.crisis_playbooks.find(query).to_list(50)
    return [CrisisPlaybookResponse(**p) for p in playbooks]


@router.get("/playbooks/{playbook_id}", response_model=CrisisPlaybookResponse)
async def get_crisis_playbook(
    playbook_id: str,
    current_user: dict = Depends(get_current_moderator)
):
    """Get a specific crisis playbook"""
    playbook = await db.crisis_playbooks.find_one({"id": playbook_id})
    if not playbook:
        raise HTTPException(status_code=404, detail="Playbook not found")
    
    return CrisisPlaybookResponse(**playbook)


# ============== USER-FACING HELP ==============

@router.get("/help")
async def get_crisis_help(
    country_code: Optional[str] = None,
    request: Request = None
):
    """
    Get crisis resources for user in need
    Public endpoint - can be accessed without auth
    """
    # Try to detect country from request if not provided
    if not country_code:
        # Could use geo-ip detection here
        country_code = "US"  # default
    
    country_code = country_code.upper()
    
    resource = await db.crisis_resources.find_one({
        "country_code": country_code,
        "is_active": True
    })
    
    if not resource:
        # Fallback to US resources
        resource = await db.crisis_resources.find_one({"country_code": "US"})
    
    if not resource:
        return {
            "message": "Crisis resources are being updated. Please call emergency services if in immediate danger.",
            "emergency": "911"
        }
    
    return {
        "country": resource["country_name"],
        "helplines": resource["helplines"],
        "text_lines": resource.get("text_lines", []),
        "chat_lines": resource.get("chat_lines", []),
        "urgent_message": "If you are in immediate danger, please call emergency services (911 in US/Canada, 999 in UK, 112 in EU)",
    }


@router.post("/help/feedback")
async def submit_resource_feedback(
    resource_id: str,
    helpful: bool,
    feedback: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """User feedback on crisis resources"""
    await db.crisis_resource_feedback.insert_one({
        "id": str(uuid.uuid4()),
        "resource_id": resource_id,
        "user_id": current_user["id"],
        "helpful": helpful,
        "feedback": feedback,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    
    return {"message": "Thank you for your feedback"}


# ============== HELPER FUNCTIONS ==============

async def log_crisis_audit(crisis_flag_id, action, actor_id, actor_type, details=None, ip_address=None):
    """Log crisis action to audit trail"""
    log_id = str(uuid.uuid4())
    log_doc = {
        "id": log_id,
        "crisis_flag_id": crisis_flag_id,
        "action": action,
        "actor_id": actor_id,
        "actor_type": actor_type,
        "details": details or {},
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ip_address": ip_address,
    }
    await db.crisis_audit_logs.insert_one(log_doc)


async def check_auto_escalation(reason, severity):
    """Check if flag should be auto-escalated based on playbook"""
    playbook = await db.crisis_playbooks.find_one({
        "trigger_reason": reason,
        "severity": severity,
        "is_active": True
    })
    
    if playbook and playbook.get("auto_escalate", False):
        # Auto-escalate to senior moderators
        await realtime_manager.send_to_role(
            role="senior_moderator",
            event="CRISIS_FLAG_AUTO_ESCALATED",
            data={
                "reason": reason,
                "severity": severity,
                "playbook": playbook["id"],
            }
        )


async def create_notification_for_role(role, notif_type, title, message, link, related_id=None):
    """Create notifications for all users with a specific role"""
    users = await db.users.find({"roles": role}).to_list(1000)
    for user in users:
        await create_notification(
            user_id=user["id"],
            notif_type=notif_type,
            title=title,
            message=message,
            link=link,
            related_id=related_id
        )


async def create_notification(user_id, notif_type, title, message, link, related_id=None):
    """Create a notification for a user"""
    notification_id = str(uuid.uuid4())
    await db.notifications.insert_one({
        "id": notification_id,
        "user_id": user_id,
        "type": notif_type,
        "title": title,
        "message": message,
        "link": link,
        "related_id": related_id,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
