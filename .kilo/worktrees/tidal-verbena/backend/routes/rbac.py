"""
RBAC (Role-Based Access Control) API Routes
Provides endpoints for role management, admin accounts, and permissions
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import logging

from core.database import db
from core.auth import get_current_user
from core.rbac import rbac_manager, Permission
from core.notifications import create_notification
from models.schemas import (
    RoleCreate, RoleUpdate, RoleResponse, AdminCreate, AdminUpdate,
    AdminResponse, AdminListResponse, ActivityLogResponse, SessionResponse,
    PermissionCheckRequest, PermissionCheckResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rbac", tags=["RBAC"])


# ============== PERMISSION CHECK DEPENDENCY ==============

async def verify_super_admin(user: dict = Depends(get_current_user)):
    """Verify user is a super admin with full permissions"""
    admin = await rbac_manager.get_admin(user["id"])
    if not admin or not admin.get("is_active"):
        raise HTTPException(status_code=403, detail="Admin access required")
    if not admin.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super admin privileges required")
    return admin


async def verify_role_admin(user: dict = Depends(get_current_user)):
    """Verify user has role management permissions"""
    admin = await rbac_manager.get_admin(user["id"])
    if not admin or not admin.get("is_active"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    has_perm = await rbac_manager.has_permission(admin["admin_id"], Permission.ROLE_VIEW.value)
    if not has_perm:
        raise HTTPException(status_code=403, detail="Role management permission required")
    return admin


async def verify_admin_management(user: dict = Depends(get_current_user)):
    """Verify user has admin management permissions"""
    admin = await rbac_manager.get_admin(user["id"])
    if not admin or not admin.get("is_active"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    has_perm = await rbac_manager.has_permission(admin["admin_id"], Permission.ADMIN_VIEW.value)
    if not has_perm:
        raise HTTPException(status_code=403, detail="Admin management permission required")
    return admin


# ============== ROLE MANAGEMENT ==============

@router.get("/roles", response_model=List[RoleResponse])
async def get_all_roles(admin: dict = Depends(verify_role_admin)):
    """Get all available roles"""
    roles = await rbac_manager.get_all_roles()
    return roles


@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(role_id: str, admin: dict = Depends(verify_role_admin)):
    """Get a specific role by ID"""
    role = await rbac_manager.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return role


@router.post("/roles", response_model=RoleResponse)
async def create_role(role_data: RoleCreate, admin: dict = Depends(verify_super_admin)):
    """Create a new custom role (super admin only)"""
    try:
        role = await rbac_manager.create_role(
            role_id=role_data.role_id,
            name=role_data.name,
            description=role_data.description,
            permissions=role_data.permissions,
            created_by=admin["admin_id"],
            inherited_from=role_data.inherited_from
        )
        
        # Log activity
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="role_created",
            details={"role_id": role_data.role_id, "name": role_data.name}
        )
        
        return role
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(role_id: str, role_data: RoleUpdate, admin: dict = Depends(verify_super_admin)):
    """Update an existing role (super admin only)"""
    try:
        updates = {k: v for k, v in role_data.model_dump().items() if v is not None}
        role = await rbac_manager.update_role(
            role_id=role_id,
            updates=updates,
            updated_by=admin["admin_id"]
        )
        
        # Log activity
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="role_updated",
            details={"role_id": role_id, "updates": updates}
        )
        
        return role
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/roles/{role_id}")
async def delete_role(role_id: str, admin: dict = Depends(verify_super_admin)):
    """Delete a custom role (super admin only)"""
    try:
        await rbac_manager.delete_role(role_id, admin["admin_id"])
        
        # Log activity
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="role_deleted",
            details={"role_id": role_id}
        )
        
        return {"message": f"Role '{role_id}' deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/permissions")
async def list_permissions(admin: dict = Depends(verify_role_admin)):
    """List all available permissions"""
    return {
        "permissions": [
            {"name": p.name, "value": p.value, "description": _get_permission_description(p.value)}
            for p in Permission
        ]
    }


def _get_permission_description(permission: str) -> str:
    """Get human-readable description for a permission"""
    descriptions = {
        "user:view": "View user profiles and information",
        "user:create": "Create new user accounts",
        "user:edit": "Edit user profile information",
        "user:delete": "Delete user accounts",
        "user:ban": "Ban or suspend user accounts",
        "user:verify": "Verify user identities",
        "content:view": "View content across the platform",
        "content:delete": "Delete user-generated content",
        "content:hide": "Hide content from visibility",
        "content:feature": "Feature content on the platform",
        "moderation:view": "View moderation queue and reports",
        "moderation:edit": "Edit moderation settings",
        "moderation:action": "Take action on moderation reports",
        "translation:view": "View translations",
        "translation:edit": "Edit translations",
        "translation:approve": "Approve translation changes",
        "translation:manage": "Manage translation workflows",
        "analytics:view": "View analytics dashboards",
        "analytics:export": "Export analytics data",
        "analytics:reports": "Access analytics reports",
        "settings:view": "View system settings",
        "settings:edit": "Edit system settings",
        "settings:api_config": "Manage API configuration",
        "settings:security": "Manage security settings",
        "financial:view": "View financial data",
        "financial:transactions": "View transactions",
        "financial:reports": "Access financial reports",
        "financial:refunds": "Process refunds",
        "admin:view": "View admin accounts",
        "admin:create": "Create new admin accounts",
        "admin:edit": "Edit admin account details",
        "admin:delete": "Delete admin accounts",
        "admin:roles": "Manage admin roles",
        "admin:assign": "Assign roles to admins",
        "role:view": "View available roles",
        "role:create": "Create new roles",
        "role:edit": "Edit existing roles",
        "role:delete": "Delete custom roles",
        "audit:view": "View audit logs",
        "audit:export": "Export audit logs",
        "audit:manage": "Manage audit log retention",
        "notification:view": "View notifications",
        "notification:send": "Send notifications to users",
        "notification:manage": "Manage notification templates",
    }
    return descriptions.get(permission, "No description available")


# ============== ADMIN ACCOUNT MANAGEMENT ==============

@router.get("/admins", response_model=AdminListResponse)
async def get_all_admins(
    page: int = 1,
    limit: int = 20,
    role_id: Optional[str] = None,
    is_active: Optional[bool] = None,
    admin: dict = Depends(verify_admin_management)
):
    """Get all admin accounts"""
    filters = {}
    if role_id:
        filters["role_id"] = role_id
    if is_active is not None:
        filters["is_active"] = is_active
    
    total = await db.admin_accounts.count_documents(filters)
    skip = (page - 1) * limit
    
    admins = await db.admin_accounts.find(
        filters,
        {"_id": 0, "password_hash": 0}
    ).skip(skip).limit(limit).to_list(None)
    
    return {
        "admins": admins,
        "total": total,
        "page": page,
        "limit": limit
    }


@router.get("/admins/{admin_id}", response_model=AdminResponse)
async def get_admin(admin_id: str, admin: dict = Depends(verify_admin_management)):
    """Get a specific admin account"""
    admin_data = await rbac_manager.get_admin(admin_id)
    if not admin_data:
        raise HTTPException(status_code=404, detail="Admin not found")
    return admin_data


@router.post("/admins", response_model=AdminResponse)
async def create_admin(admin_data: AdminCreate, request: Request, admin: dict = Depends(verify_super_admin)):
    """Create a new admin account (super admin only)"""
    try:
        # Hash password if provided
        password_hash = None
        if admin_data.password:
            from core.auth import hash_password
            password_hash = hash_password(admin_data.password)
        
        new_admin = await rbac_manager.create_admin(
            email=admin_data.email,
            full_name=admin_data.full_name,
            role_id=admin_data.role_id,
            created_by=admin["admin_id"],
            password_hash=password_hash,
            languages=admin_data.languages
        )
        
        # Get client info for logging
        client_ip = request.client.host if request.client else None
        
        # Log activity
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="admin_created",
            target_admin_id=new_admin["admin_id"],
            details={"email": admin_data.email, "role": admin_data.role_id},
            ip_address=client_ip
        )
        
        return new_admin
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/admins/{admin_id}", response_model=AdminResponse)
async def update_admin(admin_id: str, admin_data: AdminUpdate, admin: dict = Depends(verify_admin_management)):
    """Update an admin account"""
    try:
        updates = {k: v for k, v in admin_data.model_dump().items() if v is not None}
        
        # Only super admins can modify super admins
        target_admin = await rbac_manager.get_admin(admin_id)
        if target_admin and target_admin.get("is_super_admin"):
            if not admin.get("is_super_admin"):
                raise HTTPException(status_code=403, detail="Cannot modify super admin accounts")
        
        updated_admin = await rbac_manager.update_admin(
            admin_id=admin_id,
            updates=updates,
            updated_by=admin["admin_id"]
        )
        
        # Log activity
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="admin_updated",
            target_admin_id=admin_id,
            details=updates
        )
        
        return updated_admin
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admins/{admin_id}/revoke")
async def revoke_admin(admin_id: str, reason: Optional[str] = None, admin: dict = Depends(verify_super_admin)):
    """Revoke an admin's access"""
    try:
        await rbac_manager.revoke_admin(admin_id, admin["admin_id"], reason)
        
        # Terminate all sessions for this admin
        await rbac_manager.terminate_all_sessions(admin_id, admin["admin_id"])
        
        return {"message": "Admin access revoked successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admins/{admin_id}/assign-role/{new_role_id}")
async def assign_role(admin_id: str, new_role_id: str, admin: dict = Depends(verify_super_admin)):
    """Assign a different role to an admin"""
    try:
        updated_admin = await rbac_manager.assign_role(admin_id, new_role_id, admin["admin_id"])
        return updated_admin
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== TRANSLATOR LANGUAGE MANAGEMENT ==============

@router.put("/admins/{admin_id}/languages")
async def update_admin_languages(
    admin_id: str,
    languages: List[str],
    admin: dict = Depends(verify_super_admin)
):
    """Update language expertise for a translator admin"""
    # Validate language codes
    valid_languages = ["es", "fr", "de", "zh", "ar", "pt", "ja", "ko"]
    invalid_langs = [lang for lang in languages if lang not in valid_languages]
    if invalid_langs:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid language codes: {invalid_langs}. Valid codes: {valid_languages}"
        )
    
    try:
        updated_admin = await rbac_manager.update_admin(
            admin_id=admin_id,
            updates={"languages": languages},
            updated_by=admin["admin_id"]
        )
        
        # Log the update
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="admin_languages_updated",
            target_admin_id=admin_id,
            details={"languages": languages}
        )
        
        return {
            "message": "Language expertise updated successfully",
            "admin_id": admin_id,
            "languages": languages
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/translators/by-language/{lang_code}")
async def get_translators_by_language(
    lang_code: str,
    admin: dict = Depends(verify_admin_management)
):
    """Get all admins with expertise in a specific language"""
    valid_languages = ["es", "fr", "de", "zh", "ar", "pt", "ja", "ko"]
    if lang_code not in valid_languages:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid language code: {lang_code}. Valid codes: {valid_languages}"
        )
    
    admins = await rbac_manager.get_admins_by_language(lang_code)
    return {
        "language": lang_code,
        "translators": admins
    }


@router.get("/admins/{admin_id}/languages")
async def get_admin_languages(
    admin_id: str,
    admin: dict = Depends(verify_admin_management)
):
    """Get language expertise for a specific admin"""
    admin_data = await rbac_manager.get_admin(admin_id)
    if not admin_data:
        raise HTTPException(status_code=404, detail="Admin not found")
    
    return {
        "admin_id": admin_id,
        "languages": admin_data.get("languages", [])
    }


@router.get("/check-language-permission/{admin_id}/{lang_code}/{action}")
async def check_language_permission(
    admin_id: str,
    lang_code: str,
    action: str = "edit",
    admin: dict = Depends(verify_admin_management)
):
    """Check if admin can perform translation action on a specific language"""
    valid_languages = ["es", "fr", "de", "zh", "ar", "pt", "ja", "ko"]
    valid_actions = ["view", "edit", "approve"]
    
    if lang_code not in valid_languages:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid language code: {lang_code}. Valid codes: {valid_languages}"
        )
    
    if action not in valid_actions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action: {action}. Valid actions: {valid_actions}"
        )
    
    can_translate = await rbac_manager.can_translate_language(admin_id, lang_code, action)
    
    return {
        "admin_id": admin_id,
        "language": lang_code,
        "action": action,
        "allowed": can_translate
    }


# ============== PERMISSION CHECKING ==============

@router.post("/check-permissions", response_model=PermissionCheckResponse)
async def check_permissions(
    perm_request: PermissionCheckRequest,
    admin: dict = Depends(verify_admin_management)
):
    """Check if admin has specific permissions"""
    missing = []
    for perm in perm_request.permissions:
        has_perm = await rbac_manager.has_permission(admin["admin_id"], perm)
        if not has_perm:
            missing.append(perm)
    
    return {
        "granted": len(missing) == 0,
        "missing_permissions": missing
    }


@router.get("/my-permissions")
async def get_my_permissions(admin: dict = Depends(get_current_user)):
    """Get current user's permissions based on their role"""
    # Check if user is an admin
    admin_data = await rbac_manager.get_admin(admin["id"])
    if not admin_data or not admin_data.get("is_active"):
        return {
            "is_admin": False,
            "permissions": []
        }
    
    role = await rbac_manager.get_role(admin_data["role_id"])
    return {
        "is_admin": True,
        "is_super_admin": admin_data.get("is_super_admin", False),
        "role_id": admin_data["role_id"],
        "role_name": role["name"] if role else None,
        "permissions": list(role.get("resolved_permissions", set())) if role else []
    }


# ============== ACTIVITY LOGGING ==============

@router.get("/activity-log", response_model=List[ActivityLogResponse])
async def get_activity_log(
    admin_id: Optional[str] = None,
    action: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100,
    skip: int = 0,
    admin: dict = Depends(verify_admin_management)
):
    """Get admin activity log (audit trail) with pagination"""
    logs = await rbac_manager.get_activity_log(
        admin_id=admin_id,
        action=action,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        skip=skip
    )
    return logs


# ============== SESSION MANAGEMENT ==============

@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    admin_id: Optional[str] = None,
    limit: int = 100,
    skip: int = 0,
    admin: dict = Depends(verify_admin_management)
):
    """Get active admin sessions with pagination"""
    sessions = await rbac_manager.get_active_sessions(admin_id, limit, skip)
    return sessions


@router.delete("/sessions/{session_id}")
async def terminate_session(session_id: str, admin: dict = Depends(verify_admin_management)):
    """Terminate a specific admin session"""
    try:
        await rbac_manager.terminate_session(session_id, admin["admin_id"])
        return {"message": "Session terminated successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/sessions/admin/{target_admin_id}")
async def terminate_all_sessions(
    target_admin_id: str,
    admin: dict = Depends(verify_super_admin)
):
    """Terminate all sessions for an admin (super admin only)"""
    count = await rbac_manager.terminate_all_sessions(target_admin_id, admin["admin_id"])
    return {"message": f"Terminated {count} sessions"}


# ============== INITIALIZATION ==============

@router.post("/initialize")
async def initialize_rbac(admin: dict = Depends(verify_super_admin)):
    """Initialize RBAC system with default roles"""
    await rbac_manager.initialize()
    return {"message": "RBAC system initialized successfully"}


# ============== PERMISSION ESCALATION ==============

class PermissionEscalationRequest(BaseModel):
    """Schema for requesting permission escalation"""
    requested_permissions: List[str]
    reason: str
    duration_minutes: int = Field(default=60, ge=15, le=480)  # 15 min to 8 hours


class EscalationApproval(BaseModel):
    """Schema for approving/denying escalation"""
    deny_reason: Optional[str] = None


@router.post("/escalation/request")
async def request_escalation(
    escalation_request: PermissionEscalationRequest,
    admin: dict = Depends(verify_admin_management)
):
    """Request temporary permission escalation"""
    try:
        result = await rbac_manager.request_permission_escalation(
            admin_id=admin["admin_id"],
            requested_permissions=escalation_request.requested_permissions,
            reason=escalation_request.reason,
            duration_minutes=escalation_request.duration_minutes
        )
        
        await rbac_manager.log_activity(
            admin_id=admin["admin_id"],
            action="escalation_requested",
            details={
                "requested_permissions": escalation_request.requested_permissions,
                "duration_minutes": escalation_request.duration_minutes,
                "reason": escalation_request.reason
            }
        )
        
        return {
            "message": "Escalation request submitted",
            "escalation_id": result.get("escalation_id"),
            "expires_at": result.get("expires_at")
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/escalation/pending")
async def get_pending_escalations(admin: dict = Depends(verify_super_admin)):
    """Get all pending escalation requests (super admin only)"""
    escalations = await rbac_manager.get_pending_escalations()
    return {
        "escalations": escalations,
        "total": len(escalations)
    }


@router.post("/escalation/{escalation_id}/approve")
async def approve_escalation(
    escalation_id: str,
    admin: dict = Depends(verify_super_admin)
):
    """Approve a permission escalation request"""
    try:
        result = await rbac_manager.approve_escalation(
            escalation_id=escalation_id,
            approved_by=admin["admin_id"]
        )
        return {
            "message": "Escalation approved",
            "status": result.get("status")
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/escalation/{escalation_id}/deny")
async def deny_escalation(
    escalation_id: str,
    approval: EscalationApproval,
    admin: dict = Depends(verify_super_admin)
):
    """Deny a permission escalation request"""
    try:
        result = await rbac_manager.approve_escalation(
            escalation_id=escalation_id,
            approved_by=admin["admin_id"],
            deny_reason=approval.deny_reason
        )
        return {
            "message": "Escalation denied",
            "status": result.get("status")
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/escalation/{escalation_id}")
async def get_escalation(
    escalation_id: str,
    admin: dict = Depends(verify_admin_management)
):
    """Get details of a specific escalation request"""
    escalation = await db.permission_escalations.find_one({"escalation_id": escalation_id})
    if not escalation:
        raise HTTPException(status_code=404, detail="Escalation not found")
    
    # Only allow viewing own requests or super admins
    if escalation.get("admin_id") != admin["admin_id"] and not admin.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return escalation


# ============== IP-BASED ACCESS CONTROL ==============

class AllowedIPsUpdate(BaseModel):
    """Schema for updating allowed IPs"""
    allowed_ips: List[str]


@router.put("/admins/{admin_id}/allowed-ips")
async def update_allowed_ips(
    admin_id: str,
    ip_update: AllowedIPsUpdate,
    admin: dict = Depends(verify_super_admin)
):
    """Set allowed IP addresses for an admin (super admin only)"""
    try:
        # Validate IP addresses (basic validation)
        for ip in ip_update.allowed_ips:
            if not ip or len(ip) > 45:  # Max IPv6 length
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid IP address: {ip}"
                )
        
        result = await rbac_manager.set_allowed_ips(
            admin_id=admin_id,
            allowed_ips=ip_update.allowed_ips,
            updated_by=admin["admin_id"]
        )
        
        return {
            "message": "Allowed IPs updated successfully",
            "admin_id": admin_id,
            "allowed_ips": ip_update.allowed_ips
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/admins/{admin_id}/allowed-ips")
async def get_allowed_ips(
    admin_id: str,
    admin: dict = Depends(verify_admin_management)
):
    """Get allowed IP addresses for an admin"""
    admin_data = await rbac_manager.get_admin(admin_id)
    if not admin_data:
        raise HTTPException(status_code=404, detail="Admin not found")
    
    return {
        "admin_id": admin_id,
        "allowed_ips": admin_data.get("allowed_ips", [])
    }


@router.get("/check-ip-access/{admin_id}")
async def check_ip_access(
    admin_id: str,
    ip_address: str,
    admin: dict = Depends(verify_admin_management)
):
    """Check if admin can access from specific IP"""
    has_access = await rbac_manager.check_ip_access(admin_id, ip_address)
    return {
        "admin_id": admin_id,
        "ip_address": ip_address,
        "has_access": has_access
    }


# ============== PASSWORD MANAGEMENT ==============

class PasswordChangeRequest(BaseModel):
    """Schema for changing password"""
    old_password: str
    new_password: str = Field(..., min_length=12)


@router.post("/admins/{admin_id}/change-password")
async def change_password(
    admin_id: str,
    password_request: PasswordChangeRequest,
    admin: dict = Depends(verify_admin_management)
):
    """Change admin password with policy validation"""
    # Only allow self or super admin
    if admin["admin_id"] != admin_id and not admin.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Cannot change other admin's password")
    
    try:
        result = await rbac_manager.update_password_policy(
            admin_id=admin_id,
            old_password=password_request.old_password,
            new_password=password_request.new_password
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== LOGIN HISTORY ==============

@router.get("/admins/{admin_id}/login-history")
async def get_login_history(
    admin_id: str,
    limit: int = 50,
    failed_only: bool = False,
    admin: dict = Depends(verify_admin_management)
):
    """Get login history for an admin"""
    # Only allow self or super admin
    if admin["admin_id"] != admin_id and not admin.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Cannot view other admin's login history")
    
    history = await rbac_manager.get_login_history(admin_id, limit, failed_only)
    return {
        "admin_id": admin_id,
        "history": history,
        "total": len(history)
    }


@router.get("/admins/{admin_id}/failed-logins")
async def get_failed_logins(
    admin_id: str,
    since_minutes: int = 30,
    admin: dict = Depends(verify_admin_management)
):
    """Get failed login attempt count"""
    # Only allow self or super admin
    if admin["admin_id"] != admin_id and not admin.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Cannot view other admin's login attempts")
    
    count = await rbac_manager.get_failed_login_attempts(admin_id, since_minutes)
    return {
        "admin_id": admin_id,
        "failed_attempts": count,
        "time_window_minutes": since_minutes
    }


# ============== ADMIN PROFILE ==============

class AdminProfileUpdate(BaseModel):
    """Schema for updating admin profile"""
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    notification_preferences: Optional[dict] = None
    preferred_language: Optional[str] = None


@router.get("/admins/{admin_id}/profile")
async def get_admin_profile(
    admin_id: str,
    admin: dict = Depends(verify_admin_management)
):
    """Get admin profile (non-sensitive)"""
    profile = await rbac_manager.get_admin_profile(admin_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Admin not found")
    return profile


@router.put("/admins/{admin_id}/profile")
async def update_admin_profile(
    admin_id: str,
    profile_update: AdminProfileUpdate,
    admin: dict = Depends(verify_admin_management)
):
    """Update admin profile (non-privileged fields)"""
    # Only allow self
    if admin["admin_id"] != admin_id:
        raise HTTPException(status_code=403, detail="Cannot update other admin's profile")
    
    try:
        updates = {k: v for k, v in profile_update.model_dump().items() if v is not None}
        result = await rbac_manager.update_admin_profile(admin_id, updates)
        return {"message": "Profile updated successfully", "profile": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))