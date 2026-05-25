"""
RBAC Permissions API
Provides endpoints for fetching current user's permissions
"""
from fastapi import APIRouter, Depends
from typing import List

from core.database import db
from core.auth import get_current_user
from core.rbac import rbac_manager, Permission

router = APIRouter(prefix="/rbac", tags=["RBAC"])


@router.get("/my-permissions")
async def get_my_permissions(user: dict = Depends(get_current_user)):
    """Get current user's role and permissions"""
    try:
        # Get admin info
        admin = await rbac_manager.get_admin(user["id"])
        
        if not admin:
            # User is not an admin
            return {
                "role": "user",
                "permissions": [],
                "is_admin": False,
                "is_super_admin": False
            }
        
        # Get role permissions
        role_id = admin.get("role_id", "admin")
        role = await rbac_manager.get_role(role_id)
        
        permissions = role.get("permissions", []) if role else []
        
        return {
            "role": role_id,
            "permissions": permissions,
            "is_admin": admin.get("is_active", False),
            "is_super_admin": admin.get("is_super_admin", False),
            "admin_id": admin.get("admin_id")
        }
        
    except Exception as e:
        # Return basic user info on error
        return {
            "role": "user",
            "permissions": [],
            "is_admin": False,
            "is_super_admin": False
        }


@router.get("/permissions/list")
async def list_all_permissions(user: dict = Depends(get_current_user)):
    """List all available permissions in the system"""
    return {
        "permissions": [
            {
                "name": p.name,
                "value": p.value,
                "description": _get_permission_description(p.value)
            }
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
        "notification:send": "Send notifications",
        "notification:manage": "Manage notification settings",
    }
    return descriptions.get(permission, "Permission description")


@router.post("/permissions/check")
async def check_permissions(
    permissions: List[str],
    user: dict = Depends(get_current_user)
):
    """Check if user has specific permissions"""
    try:
        admin = await rbac_manager.get_admin(user["id"])
        
        if not admin or not admin.get("is_active"):
            return {
                "has_permissions": False,
                "missing": permissions
            }
        
        # Super admins have all permissions
        if admin.get("is_super_admin"):
            return {
                "has_permissions": True,
                "missing": []
            }
        
        # Check each permission
        role_id = admin.get("role_id", "admin")
        role = await rbac_manager.get_role(role_id)
        role_permissions = role.get("permissions", []) if role else []
        
        missing = [p for p in permissions if p not in role_permissions]
        
        return {
            "has_permissions": len(missing) == 0,
            "missing": missing
        }
        
    except Exception as e:
        return {
            "has_permissions": False,
            "error": str(e)
        }