"""
Role-Based Access Control (RBAC) System for GCN Backend
Provides granular permissions, role management, and admin account control
"""
import uuid
import logging
import re
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Set
from enum import Enum

from core.database import db

logger = logging.getLogger(__name__)


# ============== PERMISSION DEFINITIONS ==============

class Permission(str, Enum):
    """Granular permissions for the RBAC system"""
    # User Management
    USER_VIEW = "user:view"
    USER_CREATE = "user:create"
    USER_EDIT = "user:edit"
    USER_DELETE = "user:delete"
    USER_BAN = "user:ban"
    USER_VERIFY = "user:verify"
    
    # Content Moderation
    CONTENT_VIEW = "content:view"
    CONTENT_DELETE = "content:delete"
    CONTENT_HIDE = "content:hide"
    CONTENT_FEATURE = "content:feature"
    MODERATION_VIEW = "moderation:view"
    MODERATION_EDIT = "moderation:edit"
    MODERATION_ACTION = "moderation:action"
    
    # Translations
    TRANSLATION_VIEW = "translation:view"
    TRANSLATION_EDIT = "translation:edit"
    TRANSLATION_APPROVE = "translation:approve"
    TRANSLATION_MANAGE = "translation:manage"
    
    # Language-Specific Translation Permissions
    TRANSLATION_ES_VIEW = "translation:es:view"
    TRANSLATION_ES_EDIT = "translation:es:edit"
    TRANSLATION_ES_APPROVE = "translation:es:approve"
    TRANSLATION_FR_VIEW = "translation:fr:view"
    TRANSLATION_FR_EDIT = "translation:fr:edit"
    TRANSLATION_FR_APPROVE = "translation:fr:approve"
    TRANSLATION_DE_VIEW = "translation:de:view"
    TRANSLATION_DE_EDIT = "translation:de:edit"
    TRANSLATION_DE_APPROVE = "translation:de:approve"
    TRANSLATION_ZH_VIEW = "translation:zh:view"
    TRANSLATION_ZH_EDIT = "translation:zh:edit"
    TRANSLATION_ZH_APPROVE = "translation:zh:approve"
    TRANSLATION_AR_VIEW = "translation:ar:view"
    TRANSLATION_AR_EDIT = "translation:ar:edit"
    TRANSLATION_AR_APPROVE = "translation:ar:approve"
    TRANSLATION_PT_VIEW = "translation:pt:view"
    TRANSLATION_PT_EDIT = "translation:pt:edit"
    TRANSLATION_PT_APPROVE = "translation:pt:approve"
    TRANSLATION_JA_VIEW = "translation:ja:view"
    TRANSLATION_JA_EDIT = "translation:ja:edit"
    TRANSLATION_JA_APPROVE = "translation:ja:approve"
    TRANSLATION_KO_VIEW = "translation:ko:view"
    TRANSLATION_KO_EDIT = "translation:ko:edit"
    TRANSLATION_KO_APPROVE = "translation:ko:approve"
    
    # Analytics
    ANALYTICS_VIEW = "analytics:view"
    ANALYTICS_EXPORT = "analytics:export"
    ANALYTICS_REPORTS = "analytics:reports"
    
    # System Settings
    SETTINGS_VIEW = "settings:view"
    SETTINGS_EDIT = "settings:edit"
    SETTINGS_API_CONFIG = "settings:api_config"
    SETTINGS_SECURITY = "settings:security"
    
    # Financial Operations
    FINANCIAL_VIEW = "financial:view"
    FINANCIAL_TRANSACTIONS = "financial:transactions"
    FINANCIAL_REPORTS = "financial:reports"
    FINANCIAL_REFUNDS = "financial:refunds"
    
    # Admin Management
    ADMIN_VIEW = "admin:view"
    ADMIN_CREATE = "admin:create"
    ADMIN_EDIT = "admin:edit"
    ADMIN_DELETE = "admin:delete"
    ADMIN_ROLES = "admin:roles"
    ADMIN_ASSIGN = "admin:assign"
    
    # Role Management
    ROLE_VIEW = "role:view"
    ROLE_CREATE = "role:create"
    ROLE_EDIT = "role:edit"
    ROLE_DELETE = "role:delete"
    
    # Audit & Logs
    AUDIT_VIEW = "audit:view"
    AUDIT_EXPORT = "audit:export"
    AUDIT_MANAGE = "audit:manage"
    
    # Notifications
    NOTIFICATION_VIEW = "notification:view"
    NOTIFICATION_SEND = "notification:send"
    NOTIFICATION_MANAGE = "notification:manage"
    
    @property
    def description(self) -> str:
        """Get human-readable description for this permission"""
        return self._descriptions.get(self.value, "No description available")
    
    @classmethod
    def get_all_with_descriptions(cls) -> List[dict]:
        """Get all permissions with their descriptions"""
        return [
            {"name": p.name, "value": p.value, "description": p.description}
            for p in cls
        ]
    
    _descriptions = {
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
        # Language-specific translation permissions
        "translation:es:view": "View Spanish translations",
        "translation:es:edit": "Edit Spanish translations",
        "translation:es:approve": "Approve Spanish translations",
        "translation:fr:view": "View French translations",
        "translation:fr:edit": "Edit French translations",
        "translation:fr:approve": "Approve French translations",
        "translation:de:view": "View German translations",
        "translation:de:edit": "Edit German translations",
        "translation:de:approve": "Approve German translations",
        "translation:zh:view": "View Chinese translations",
        "translation:zh:edit": "Edit Chinese translations",
        "translation:zh:approve": "Approve Chinese translations",
        "translation:ar:view": "View Arabic translations",
        "translation:ar:edit": "Edit Arabic translations",
        "translation:ar:approve": "Approve Arabic translations",
        "translation:pt:view": "View Portuguese translations",
        "translation:pt:edit": "Edit Portuguese translations",
        "translation:pt:approve": "Approve Portuguese translations",
        "translation:ja:view": "View Japanese translations",
        "translation:ja:edit": "Edit Japanese translations",
        "translation:ja:approve": "Approve Japanese translations",
        "translation:ko:view": "View Korean translations",
        "translation:ko:edit": "Edit Korean translations",
        "translation:ko:approve": "Approve Korean translations",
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


# ============== DEFAULT ROLES ==============

DEFAULT_ROLES = {
    "super_admin": {
        "name": "Super Administrator",
        "description": "Full system access with all permissions",
        "permissions": [p.value for p in Permission],
        "is_system": True,
        "is_root": True,
        "inherited_from": None
    },
    "content_moderator": {
        "name": "Content Moderator",
        "description": "Moderate user-generated content",
        "permissions": [
            Permission.USER_VIEW.value,
            Permission.CONTENT_VIEW.value,
            Permission.CONTENT_DELETE.value,
            Permission.CONTENT_HIDE.value,
            Permission.MODERATION_VIEW.value,
            Permission.MODERATION_EDIT.value,
            Permission.MODERATION_ACTION.value,
            Permission.ANALYTICS_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    },
    "analytics_viewer": {
        "name": "Analytics Viewer",
        "description": "View analytics and reports",
        "permissions": [
            Permission.USER_VIEW.value,
            Permission.ANALYTICS_VIEW.value,
            Permission.ANALYTICS_REPORTS.value,
            Permission.AUDIT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    },
    "translator": {
        "name": "Translator",
        "description": "Manage translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    },
    # Language-specific translator roles
    "translator_spanish": {
        "name": "Spanish Translator",
        "description": "Manage Spanish translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_ES_VIEW.value,
            Permission.TRANSLATION_ES_EDIT.value,
            Permission.TRANSLATION_ES_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_french": {
        "name": "French Translator",
        "description": "Manage French translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_FR_VIEW.value,
            Permission.TRANSLATION_FR_EDIT.value,
            Permission.TRANSLATION_FR_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_german": {
        "name": "German Translator",
        "description": "Manage German translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_DE_VIEW.value,
            Permission.TRANSLATION_DE_EDIT.value,
            Permission.TRANSLATION_DE_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_chinese": {
        "name": "Chinese Translator",
        "description": "Manage Chinese translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_ZH_VIEW.value,
            Permission.TRANSLATION_ZH_EDIT.value,
            Permission.TRANSLATION_ZH_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_arabic": {
        "name": "Arabic Translator",
        "description": "Manage Arabic translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_AR_VIEW.value,
            Permission.TRANSLATION_AR_EDIT.value,
            Permission.TRANSLATION_AR_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_portuguese": {
        "name": "Portuguese Translator",
        "description": "Manage Portuguese translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_PT_VIEW.value,
            Permission.TRANSLATION_PT_EDIT.value,
            Permission.TRANSLATION_PT_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_japanese": {
        "name": "Japanese Translator",
        "description": "Manage Japanese translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_JA_VIEW.value,
            Permission.TRANSLATION_JA_EDIT.value,
            Permission.TRANSLATION_JA_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "translator_korean": {
        "name": "Korean Translator",
        "description": "Manage Korean translations and localization",
        "permissions": [
            Permission.TRANSLATION_VIEW.value,
            Permission.TRANSLATION_EDIT.value,
            Permission.TRANSLATION_APPROVE.value,
            Permission.TRANSLATION_KO_VIEW.value,
            Permission.TRANSLATION_KO_EDIT.value,
            Permission.TRANSLATION_KO_APPROVE.value,
            Permission.CONTENT_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": "translator"
    },
    "user_manager": {
        "name": "User Manager",
        "description": "Manage user accounts and verification",
        "permissions": [
            Permission.USER_VIEW.value,
            Permission.USER_CREATE.value,
            Permission.USER_EDIT.value,
            Permission.USER_VERIFY.value,
            Permission.USER_BAN.value,
            Permission.ANALYTICS_VIEW.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    },
    "financial_analyst": {
        "name": "Financial Analyst",
        "description": "View financial data and reports",
        "permissions": [
            Permission.FINANCIAL_VIEW.value,
            Permission.FINANCIAL_TRANSACTIONS.value,
            Permission.FINANCIAL_REPORTS.value,
            Permission.ANALYTICS_VIEW.value,
            Permission.ANALYTICS_REPORTS.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    },
    "support": {
        "name": "Support Staff",
        "description": "Basic support and user assistance",
        "permissions": [
            Permission.USER_VIEW.value,
            Permission.USER_EDIT.value,
            Permission.CONTENT_VIEW.value,
            Permission.NOTIFICATION_SEND.value,
        ],
        "is_system": True,
        "is_root": False,
        "inherited_from": None
    }
}


# ============== RBAC MANAGER ==============

class RBACManager:
    """Core RBAC management class"""
    
    def __init__(self):
        self._role_cache: Dict[str, dict] = {}
        self._permission_cache: Dict[str, Set[str]] = {}
        self._cache_ttl_seconds = 300  # 5 minutes default TTL
    
    async def initialize(self):
        """Initialize default roles in the database"""
        for role_id, role_data in DEFAULT_ROLES.items():
            existing = await db.admin_roles.find_one({"role_id": role_id})
            if not existing:
                role_doc = {
                    "role_id": role_id,
                    "name": role_data["name"],
                    "description": role_data["description"],
                    "permissions": role_data["permissions"],
                    "is_system": role_data["is_system"],
                    "is_root": role_data["is_root"],
                    "inherited_from": role_data["inherited_from"],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "created_by": "system"
                }
                await db.admin_roles.insert_one(role_doc)
                logger.info(f"Created default role: {role_id}")
    
    def _validate_permissions(self, permissions: List[str]) -> None:
        """Validate that all permissions are valid Permission enum values"""
        valid_permissions = {p.value for p in Permission}
        invalid_permissions = set(permissions) - valid_permissions
        if invalid_permissions:
            raise ValueError(f"Invalid permissions: {invalid_permissions}")
    
    async def get_role(self, role_id: str) -> Optional[dict]:
        """Get role by ID with permission inheritance resolved and TTL-based caching"""
        # Check if cache entry exists and is not expired
        if role_id in self._role_cache:
            cached_role = self._role_cache[role_id]
            cached_time = cached_role.get("_cached_at", 0)
            import time
            if time.time() - cached_time < self._cache_ttl_seconds:
                return cached_role
            else:
                # Cache expired, remove it
                del self._role_cache[role_id]
        
        role = await db.admin_roles.find_one({"role_id": role_id})
        if role:
            # Resolve inherited permissions
            role["resolved_permissions"] = await self._resolve_permissions(role)
            # Add cache timestamp
            import time
            role["_cached_at"] = time.time()
            self._role_cache[role_id] = role
        return role
    
    async def _resolve_permissions(self, role: dict) -> Set[str]:
        """Resolve permissions including inherited from parent roles"""
        permissions = set(role.get("permissions", []))
        
        # Handle inheritance
        if role.get("inherited_from"):
            parent = await self.get_role(role["inherited_from"])
            if parent:
                parent_perms = parent.get("resolved_permissions", set())
                permissions.update(parent_perms)
        
        return permissions
    
    async def get_all_roles(self) -> List[dict]:
        """Get all roles"""
        return await db.admin_roles.find({}, {"_id": 0}).to_list(None)
    
    async def create_role(self, role_id: str, name: str, description: str,
                          permissions: List[str], created_by: str,
                          inherited_from: Optional[str] = None) -> dict:
        """Create a new custom role"""
        # Check for duplicate
        existing = await db.admin_roles.find_one({"role_id": role_id})
        if existing:
            raise ValueError(f"Role with ID '{role_id}' already exists")
        
        # Validate permissions
        self._validate_permissions(permissions)
        
        # Validate inherited role exists
        if inherited_from:
            parent_role = await self.get_role(inherited_from)
            if not parent_role:
                raise ValueError(f"Parent role '{inherited_from}' does not exist")
        
        role_doc = {
            "role_id": role_id,
            "name": name,
            "description": description,
            "permissions": permissions,
            "is_system": False,
            "is_root": False,
            "inherited_from": inherited_from,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "created_by": created_by
        }
        
        await db.admin_roles.insert_one(role_doc)
        
        # Clear cache
        self._role_cache.clear()
        
        logger.info(f"Role created: {role_id} by {created_by}")
        return role_doc
    
    async def update_role(self, role_id: str, updates: dict, updated_by: str) -> dict:
        """Update an existing role"""
        role = await self.get_role(role_id)
        if not role:
            raise ValueError(f"Role '{role_id}' not found")
        
        if role.get("is_system") and not role.get("is_root"):
            raise ValueError("Cannot modify system roles")
        
        allowed_updates = ["name", "description", "permissions", "inherited_from"]
        update_doc = {k: v for k, v in updates.items() if k in allowed_updates}
        
        # Validate permissions if being updated
        if "permissions" in update_doc:
            self._validate_permissions(update_doc["permissions"])
        
        # Validate inherited_from if being updated
        if "inherited_from" in update_doc and update_doc["inherited_from"]:
            parent_role = await self.get_role(update_doc["inherited_from"])
            if not parent_role:
                raise ValueError(f"Parent role '{update_doc['inherited_from']}' does not exist")
        
        update_doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        update_doc["updated_by"] = updated_by
        
        await db.admin_roles.update_one(
            {"role_id": role_id},
            {"$set": update_doc}
        )
        
        # Clear cache
        self._role_cache.clear()
        
        logger.info(f"Role updated: {role_id} by {updated_by}")
        return await self.get_role(role_id)
    
    async def delete_role(self, role_id: str, deleted_by: str) -> bool:
        """Delete a custom role"""
        role = await self.get_role(role_id)
        if not role:
            raise ValueError(f"Role '{role_id}' not found")
        
        if role.get("is_system"):
            raise ValueError("Cannot delete system roles")
        
        # Check if any admins are assigned to this role
        admins_with_role = await db.admin_accounts.count_documents({"role_id": role_id})
        if admins_with_role > 0:
            raise ValueError(f"Cannot delete role - {admins_with_role} admin(s) assigned to this role")
        
        await db.admin_roles.delete_one({"role_id": role_id})
        
        # Clear cache
        self._role_cache.clear()
        
        logger.info(f"Role deleted: {role_id} by {deleted_by}")
        return True
    
    async def has_permission(self, admin_id: str, permission: str) -> bool:
        """Check if admin has a specific permission"""
        admin = await self.get_admin(admin_id)
        if not admin:
            return False
        
        role = await self.get_role(admin.get("role_id"))
        if not role:
            return False
        
        resolved_perms = role.get("resolved_permissions", set())
        
        # Check direct permission
        if permission in resolved_perms:
            return True
        
        # Check language-specific permission based on admin's languages
        # If admin has language expertise (e.g., "es"), they get those language permissions
        admin_languages = admin.get("languages", [])
        
        # Parse permission to check if it's language-specific
        if ":" in permission:
            parts = permission.split(":")
            if len(parts) >= 2:
                lang_code = parts[1]
                # Check if this is a valid language code
                valid_languages = ["es", "fr", "de", "zh", "ar", "pt", "ja", "ko"]
                if lang_code in valid_languages:
                    # If admin has expertise in this language, grant the permission
                    if lang_code in admin_languages:
                        # Map language-specific permission
                        base_action = ":".join(parts[2:]) if len(parts) > 2 else "view"
                        lang_perm = f"translation:{lang_code}:{base_action}"
                        return lang_perm in resolved_perms or permission in resolved_perms
        
        return False
    
    async def get_admin(self, admin_id: str) -> Optional[dict]:
        """Get admin account by ID"""
        return await db.admin_accounts.find_one({"admin_id": admin_id})
    
    async def get_admin_by_email(self, email: str) -> Optional[dict]:
        """Get admin account by email"""
        return await db.admin_accounts.find_one({"email": email})
    
    async def create_admin(self, email: str, full_name: str, role_id: str,
                           created_by: str, password_hash: str = None,
                           languages: List[str] = None) -> dict:
        """Create a new admin account"""
        # Validate role exists
        role = await self.get_role(role_id)
        if not role:
            raise ValueError(f"Role '{role_id}' does not exist")
        
        # Check for duplicate email
        existing = await self.get_admin_by_email(email)
        if existing:
            raise ValueError(f"Admin with email '{email}' already exists")
        
        admin_id = str(uuid.uuid4())
        admin_doc = {
            "admin_id": admin_id,
            "email": email,
            "full_name": full_name,
            "role_id": role_id,
            "password_hash": password_hash,
            "is_active": True,
            "is_super_admin": role.get("is_root", False),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": created_by,
            "last_login": None,
            "login_count": 0,
            "languages": languages or []  # Language expertise for translators
        }
        
        await db.admin_accounts.insert_one(admin_doc)
        
        # Log the creation
        await self.log_activity(
            admin_id=created_by,
            action="admin_created",
            target_admin_id=admin_id,
            details={"email": email, "role": role_id}
        )
        
        logger.info(f"Admin created: {email} with role {role_id} by {created_by}")
        return admin_doc
    
    async def update_admin(self, admin_id: str, updates: dict, updated_by: str) -> dict:
        """Update admin account"""
        admin = await self.get_admin(admin_id)
        if not admin:
            raise ValueError(f"Admin '{admin_id}' not found")
        
        allowed_updates = ["full_name", "role_id", "is_active", "languages"]
        update_doc = {k: v for k, v in updates.items() if k in allowed_updates}
        update_doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        update_doc["updated_by"] = updated_by
        
        # If role is being changed, check if new role exists
        if "role_id" in update_doc:
            role = await self.get_role(update_doc["role_id"])
            if not role:
                raise ValueError(f"Role '{update_doc['role_id']}' does not exist")
            update_doc["is_super_admin"] = role.get("is_root", False)
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": update_doc}
        )
        
        # Log the update
        await self.log_activity(
            admin_id=updated_by,
            action="admin_updated",
            target_admin_id=admin_id,
            details=update_doc
        )
        
        logger.info(f"Admin updated: {admin_id} by {updated_by}")
        return await self.get_admin(admin_id)
    
    async def revoke_admin(self, admin_id: str, revoked_by: str, reason: str = None) -> bool:
        """Revoke admin access"""
        admin = await self.get_admin(admin_id)
        if not admin:
            raise ValueError(f"Admin '{admin_id}' not found")
        
        # Prevent self-revocation
        if admin_id == revoked_by:
            raise ValueError("Cannot revoke your own admin access")
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": {
                "is_active": False,
                "revoked_at": datetime.now(timezone.utc).isoformat(),
                "revoked_by": revoked_by,
                "revoke_reason": reason
            }}
        )
        
        # Log the revocation
        await self.log_activity(
            admin_id=revoked_by,
            action="admin_revoked",
            target_admin_id=admin_id,
            details={"reason": reason}
        )
        
        logger.info(f"Admin revoked: {admin_id} by {revoked_by}")
        return True
    
    async def get_all_admins(self, filters: dict = None) -> List[dict]:
        """Get all admin accounts with optional filters"""
        query = filters or {}
        return await db.admin_accounts.find(query, {"_id": 0, "password_hash": 0}).to_list(None)
    
    async def get_admins_by_language(self, lang_code: str) -> List[dict]:
        """Get all admin accounts with specific language expertise"""
        return await db.admin_accounts.find(
            {"languages": lang_code},
            {"_id": 0, "password_hash": 0}
        ).to_list(None)
    
    async def can_translate_language(self, admin_id: str, lang_code: str, action: str = "edit") -> bool:
        """Check if admin can perform translation action on specific language"""
        admin = await self.get_admin(admin_id)
        if not admin or not admin.get("is_active"):
            return False
        
        # Admin's languages
        admin_languages = admin.get("languages", [])
        
        # If admin has language expertise, they can perform the action
        if lang_code in admin_languages:
            # Check if role has the base translation permission
            role = await self.get_role(admin.get("role_id"))
            if not role:
                return False
            
            resolved_perms = role.get("resolved_permissions", set())
            
            # Check for base translation permission
            base_perm = f"translation:{action}"
            if base_perm in resolved_perms:
                return True
            
            # Also check specific language permission
            lang_perm = f"translation:{lang_code}:{action}"
            if lang_perm in resolved_perms:
                return True
        
        return False
    
    # ============== PERMISSION ESCALATION ==============
    
    async def request_permission_escalation(self, admin_id: str, requested_permissions: List[str],
                                             reason: str, duration_minutes: int = 60) -> dict:
        """Request temporary permission escalation"""
        admin = await self.get_admin(admin_id)
        if not admin or not admin.get("is_active"):
            raise ValueError("Admin not found or inactive")
        
        escalation_id = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
        
        escalation_doc = {
            "escalation_id": escalation_id,
            "admin_id": admin_id,
            "requested_permissions": requested_permissions,
            "reason": reason,
            "status": "pending",
            "requested_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": expires_at.isoformat(),
            "duration_minutes": duration_minutes
        }
        
        await db.permission_escalations.insert_one(escalation_doc)
        
        # Notify super admins
        super_admins = await db.admin_accounts.find({
            "is_super_admin": True,
            "is_active": True
        }).to_list(None)
        
        for sa in super_admins:
            await create_notification(
                user_id=sa["admin_id"],
                notif_type="permission_escalation_request",
                title="Permission Escalation Request",
                message=f"Admin {admin.get('full_name')} requests temporary permissions: {', '.join(requested_permissions)}",
                link=f"/admin/rbac/escalations/{escalation_id}"
            )
        
        return escalation_doc
    
    async def approve_escalation(self, escalation_id: str, approved_by: str, deny_reason: str = None) -> dict:
        """Approve or deny a permission escalation request"""
        escalation = await db.permission_escalations.find_one({"escalation_id": escalation_id})
        if not escalation:
            raise ValueError("Escalation request not found")
        
        if escalation.get("status") != "pending":
            raise ValueError("Escalation request already processed")
        
        status = "approved" if not deny_reason else "denied"
        update_doc = {
            "status": status,
            "approved_by": approved_by,
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        
        if deny_reason:
            update_doc["deny_reason"] = deny_reason
        
        await db.permission_escalations.update_one(
            {"escalation_id": escalation_id},
            {"$set": update_doc}
        )
        
        # If approved, create temporary permission grant
        if status == "approved":
            temp_perms = escalation.get("requested_permissions", [])
            admin_id = escalation.get("admin_id")
            
            # Add temporary permissions to admin
            admin = await self.get_admin(admin_id)
            current_temp = admin.get("temporary_permissions", [])
            current_temp.extend(temp_perms)
            
            await db.admin_accounts.update_one(
                {"admin_id": admin_id},
                {"$set": {"temporary_permissions": current_temp}}
            )
            
            # Notify admin
            await create_notification(
                user_id=admin_id,
                notif_type="permission_escalation_approved",
                title="Permission Escalation Approved",
                message=f"Your temporary permissions have been approved for {escalation.get('duration_minutes')} minutes"
            )
        else:
            # Notify admin of denial
            admin_id = escalation.get("admin_id")
            await create_notification(
                user_id=admin_id,
                notif_type="permission_escalation_denied",
                title="Permission Escalation Denied",
                message=f"Your permission escalation request was denied: {deny_reason}"
            )
        
        # Log the action
        await self.log_activity(
            admin_id=approved_by,
            action=f"escalation_{status}",
            target_admin_id=escalation.get("admin_id"),
            details={"escalation_id": escalation_id, "reason": deny_reason}
        )
        
        return await db.permission_escalations.find_one({"escalation_id": escalation_id})
    
    async def get_pending_escalations(self) -> List[dict]:
        """Get all pending permission escalation requests"""
        return await db.permission_escalations.find(
            {"status": "pending"}
        ).sort("requested_at", -1).to_list(None)
    
    # ============== IP-BASED ACCESS CONTROL ==============
    
    async def check_ip_access(self, admin_id: str, ip_address: str) -> bool:
        """Check if admin can access from IP address"""
        admin = await self.get_admin(ip_address)
        if not admin:
            return False
        
        # If no IP restrictions, allow access
        allowed_ips = admin.get("allowed_ips", [])
        if not allowed_ips:
            return True
        
        # Check if IP is in allowed list
        return ip_address in allowed_ips
    
    async def set_allowed_ips(self, admin_id: str, allowed_ips: List[str], updated_by: str) -> dict:
        """Set allowed IP addresses for an admin"""
        admin = await self.get_admin(admin_id)
        if not admin:
            raise ValueError("Admin not found")
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": {"allowed_ips": allowed_ips}}
        )
        
        await self.log_activity(
            admin_id=updated_by,
            action="admin_ips_updated",
            target_admin_id=admin_id,
            details={"allowed_ips": allowed_ips}
        )
        
        return await self.get_admin(admin_id)
    
    async def add_session_ip_validation(self, session_id: str, ip_address: str) -> bool:
        """Validate session IP matches allowed IPs"""
        session = await db.admin_sessions.find_one({"session_id": session_id})
        if not session:
            return False
        
        admin = await self.get_admin(session.get("admin_id"))
        if not admin:
            return False
        
        allowed_ips = admin.get("allowed_ips", [])
        
        # No restrictions if no allowed IPs set
        if not allowed_ips:
            return True
        
        return ip_address in allowed_ips
    
    # ============== PASSWORD POLICY ==============
    
    def validate_password_policy(self, password: str) -> tuple[bool, List[str]]:
        """Validate password against policy requirements"""
        errors = []
        
        if len(password) < 12:
            errors.append("Password must be at least 12 characters")
        if not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")
        if not re.search(r"[0-9]", password):
            errors.append("Password must contain at least one number")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            errors.append("Password must contain at least one special character")
        
        return (len(errors) == 0, errors)
    
    async def update_password_policy(self, admin_id: str, old_password: str, 
                                     new_password: str) -> dict:
        """Update admin password with policy validation"""
        admin = await self.get_admin(admin_id)
        if not admin:
            raise ValueError("Admin not found")
        
        # Validate new password
        is_valid, errors = self.validate_password_policy(new_password)
        if not is_valid:
            raise ValueError("; ".join(errors))
        
        # Verify old password if exists
        if admin.get("password_hash"):
            from core.auth import verify_password
            if not verify_password(old_password, admin["password_hash"]):
                raise ValueError("Current password is incorrect")
        
        # Hash and update password
        from core.auth import hash_password
        new_hash = hash_password(new_password)
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": {
                "password_hash": new_hash,
                "password_changed_at": datetime.now(timezone.utc).isoformat(),
                "password_changed_by": admin_id,
                "force_password_change": False
            }}
        )
        
        await self.log_activity(
            admin_id=admin_id,
            action="password_changed",
            details={"timestamp": datetime.now(timezone.utc).isoformat()}
        )
        
        return {"message": "Password updated successfully"}
    
    # ============== LOGIN HISTORY ==============
    
    async def record_login(self, admin_id: str, ip_address: str, 
                          user_agent: str = None, success: bool = True) -> dict:
        """Record admin login attempt"""
        login_doc = {
            "id": str(uuid.uuid4()),
            "admin_id": admin_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "success": success,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await db.admin_login_history.insert_one(login_doc)
        
        # Update admin's last login if successful
        if success:
            await db.admin_accounts.update_one(
                {"admin_id": admin_id},
                {"$inc": {"login_count": 1},
                 "$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
            )
        
        return login_doc
    
    async def get_login_history(self, admin_id: str, limit: int = 50, 
                               failed_only: bool = False) -> List[dict]:
        """Get login history for an admin"""
        query = {"admin_id": admin_id}
        if failed_only:
            query["success"] = False
        
        return await db.admin_login_history.find(
            query
        ).sort("timestamp", -1).limit(limit).to_list(None)
    
    async def get_failed_login_attempts(self, admin_id: str, 
                                       since_minutes: int = 30) -> int:
        """Count failed login attempts in time window"""
        since = datetime.now(timezone.utc) - timedelta(minutes=since_minutes)
        
        return await db.admin_login_history.count_documents({
            "admin_id": admin_id,
            "success": False,
            "timestamp": {"$gte": since.isoformat()}
        })
    
    # ============== ADMIN PROFILE ==============
    
    async def update_admin_profile(self, admin_id: str, updates: dict) -> dict:
        """Update admin profile (non-privileged fields)"""
        allowed_fields = ["full_name", "phone", "avatar_url", "bio", 
                         "notification_preferences", "preferred_language"]
        
        filtered = {k: v for k, v in updates.items() if k in allowed_fields}
        if not filtered:
            raise ValueError("No valid fields to update")
        
        filtered["profile_updated_at"] = datetime.now(timezone.utc).isoformat()
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": filtered}
        )
        
        return await self.get_admin(admin_id)
    
    async def get_admin_profile(self, admin_id: str) -> dict:
        """Get admin profile (non-sensitive)"""
        admin = await self.get_admin(admin_id)
        if not admin:
            return None
        
        # Remove sensitive fields
        safe_fields = ["admin_id", "email", "full_name", "role_id", 
                      "is_active", "is_super_admin", "created_at", "last_login",
                      "login_count", "languages", "phone", "avatar_url", "bio",
                      "notification_preferences", "preferred_language"]
        
        return {k: v for k, v in admin.items() if k in safe_fields}
    
    async def assign_role(self, admin_id: str, new_role_id: str, assigned_by: str) -> dict:
        """Assign a different role to an admin"""
        role = await self.get_role(new_role_id)
        if not role:
            raise ValueError(f"Role '{new_role_id}' does not exist")
        
        admin = await self.get_admin(admin_id)
        if not admin:
            raise ValueError(f"Admin '{admin_id}' not found")
        
        old_role_id = admin.get("role_id")
        
        await db.admin_accounts.update_one(
            {"admin_id": admin_id},
            {"$set": {
                "role_id": new_role_id,
                "is_super_admin": role.get("is_root", False),
                "role_changed_at": datetime.now(timezone.utc).isoformat(),
                "role_changed_by": assigned_by
            }}
        )
        
        # Log the role change
        await self.log_activity(
            admin_id=assigned_by,
            action="role_assigned",
            target_admin_id=admin_id,
            details={"old_role": old_role_id, "new_role": new_role_id}
        )
        
        logger.info(f"Role {new_role_id} assigned to admin {admin_id} by {assigned_by}")
        return await self.get_admin(admin_id)
    
    # ============== ACTIVITY LOGGING ==============
    
    # Sensitive fields that should never be logged
    SENSITIVE_FIELDS = {"password", "password_hash", "secret", "token", "key", "api_key", "secret_key"}
    
    def _sanitize_details(self, details: dict) -> dict:
        """Remove sensitive fields from details before logging"""
        if not details:
            return {}
        return {k: v for k, v in details.items() if k.lower() not in self.SENSITIVE_FIELDS}
    
    async def log_activity(self, admin_id: str, action: str, target_admin_id: str = None,
                           details: dict = None, ip_address: str = None) -> dict:
        """Log admin activity for audit trail"""
        # Sanitize details to remove sensitive information
        sanitized_details = self._sanitize_details(details)
        
        log_entry = {
            "id": str(uuid.uuid4()),
            "admin_id": admin_id,
            "action": action,
            "target_admin_id": target_admin_id,
            "details": sanitized_details,
            "ip_address": ip_address,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await db.admin_activity_log.insert_one(log_entry)
        return log_entry
    
    async def get_activity_log(self, admin_id: str = None, action: str = None,
                                start_date: str = None, end_date: str = None,
                                limit: int = 100, skip: int = 0) -> List[dict]:
        """Get activity log entries with filters and pagination"""
        query = {}
        if admin_id:
            query["admin_id"] = admin_id
        if action:
            query["action"] = action
        if start_date or end_date:
            query["timestamp"] = {}
            if start_date:
                query["timestamp"]["$gte"] = start_date
            if end_date:
                query["timestamp"]["$lte"] = end_date
        
        return await db.admin_activity_log.find(query).sort("timestamp", -1).skip(skip).limit(limit).to_list(None)
    
    # ============== SESSION MANAGEMENT ==============
    
    async def create_session(self, admin_id: str, ip_address: str = None,
                             user_agent: str = None) -> dict:
        """Create a new admin session"""
        session_id = str(uuid.uuid4())
        session_doc = {
            "session_id": session_id,
            "admin_id": admin_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_activity": datetime.now(timezone.utc).isoformat(),
            "is_active": True
        }
        
        await db.admin_sessions.insert_one(session_doc)
        return session_doc
    
    async def get_active_sessions(self, admin_id: str = None, limit: int = 100, skip: int = 0) -> List[dict]:
        """Get all active sessions with pagination"""
        query = {"is_active": True}
        if admin_id:
            query["admin_id"] = admin_id
        
        return await db.admin_sessions.find(query).sort("last_activity", -1).skip(skip).limit(limit).to_list(None)
    
    async def terminate_session(self, session_id: str, terminated_by: str = None) -> bool:
        """Terminate a specific session"""
        session = await db.admin_sessions.find_one({"session_id": session_id})
        if not session:
            raise ValueError(f"Session '{session_id}' not found")
        
        await db.admin_sessions.update_one(
            {"session_id": session_id},
            {"$set": {
                "is_active": False,
                "terminated_at": datetime.now(timezone.utc).isoformat(),
                "terminated_by": terminated_by
            }}
        )
        
        logger.info(f"Session terminated: {session_id}")
        return True
    
    async def terminate_all_sessions(self, admin_id: str, terminated_by: str = None) -> int:
        """Terminate all sessions for an admin"""
        result = await db.admin_sessions.update_many(
            {"admin_id": admin_id, "is_active": True},
            {"$set": {
                "is_active": False,
                "terminated_at": datetime.now(timezone.utc).isoformat(),
                "terminated_by": terminated_by
            }}
        )
        
        logger.info(f"Terminated {result.modified_count} sessions for admin {admin_id}")
        return result.modified_count
    
    async def refresh_session(self, session_id: str) -> bool:
        """Update session last activity timestamp"""
        result = await db.admin_sessions.update_one(
            {"session_id": session_id, "is_active": True},
            {"$set": {"last_activity": datetime.now(timezone.utc).isoformat()}}
        )
        return result.modified_count > 0


# ============== PERMISSION CHECKER ==============

class PermissionChecker:
    """Dependency class for FastAPI to check permissions"""
    
    def __init__(self, required_permissions: List[str]):
        self.required_permissions = required_permissions
    
    async def __call__(self, admin_id: str = None) -> bool:
        """Check if admin has all required permissions"""
        if not admin_id:
            return False
        
        # Use global rbac_manager singleton instead of creating new instance
        for perm in self.required_permissions:
            if not await rbac_manager.has_permission(admin_id, perm):
                return False
        return True


# Global RBAC manager instance
rbac_manager = RBACManager()


# ============== ADMIN NOTIFICATION HELPERS ==============

async def notify_admin_event(event_type: str, admin_id: str, details: dict):
    """
    Send notifications for admin events to relevant administrators.
    
    Args:
        event_type: Type of event (admin_created, admin_revoked, role_changed, etc.)
        admin_id: Admin who triggered the event
        details: Event details
    """
    from core.notifications import create_notification
    from core.database import db
    
    # Get admin details
    admin = await rbac_manager.get_admin(admin_id)
    if not admin:
        return
    
    # Determine notification message based on event type
    messages = {
        "admin_created": {
            "title": "New Admin Created",
            "message": f"New admin account created: {details.get('email', 'Unknown')}"
        },
        "admin_revoked": {
            "title": "Admin Access Revoked",
            "message": f"Admin access has been revoked for: {details.get('email', 'Unknown')}"
        },
        "role_changed": {
            "title": "Admin Role Changed",
            "message": f"Role changed for admin: {details.get('email', 'Unknown')}"
        },
        "role_created": {
            "title": "New Role Created",
            "message": f"New role created: {details.get('role_name', 'Unknown')}"
        },
        "role_updated": {
            "title": "Role Updated",
            "message": f"Role updated: {details.get('role_id', 'Unknown')}"
        },
        "role_deleted": {
            "title": "Role Deleted",
            "message": f"Role deleted: {details.get('role_id', 'Unknown')}"
        },
        "session_terminated": {
            "title": "Admin Session Terminated",
            "message": f"Admin session has been terminated for security reasons"
        }
    }
    
    msg_data = messages.get(event_type, {
        "title": "Admin Event",
        "message": "An admin event has occurred"
    })
    
    # Get super admins who should receive these notifications
    super_admins = await db.admin_accounts.find(
        {"is_super_admin": True, "is_active": True}
    ).to_list(None)
    
    # Send notifications to all super admins
    for super_admin in super_admins:
        # Don't notify the admin who triggered the event
        if super_admin.get("admin_id") != admin_id:
            await create_notification(
                user_id=super_admin.get("admin_id"),
                notif_type=f"admin_{event_type}",
                title=msg_data["title"],
                message=msg_data["message"],
                send_email=True
            )


async def notify_admin_action(target_admin_id: str, action: str, performed_by: str):
    """
    Notify an admin that an action was performed on their account.
    
    Args:
        target_admin_id: Admin account affected
        action: Action performed
        performed_by: Admin who performed the action
    """
    from core.notifications import create_notification
    
    target_admin = await rbac_manager.get_admin(target_admin_id)
    if not target_admin:
        return
    
    performer = await rbac_manager.get_admin(performed_by)
    performer_name = performer.get("full_name", "Admin") if performer else "Admin"
    
    messages = {
        "role_changed": {
            "title": "Your Role Has Been Changed",
            "message": f"{performer_name} has changed your admin role."
        },
        "revoked": {
            "title": "Your Admin Access Has Been Revoked",
            "message": f"Your admin access has been revoked by {performer_name}."
        },
        "suspended": {
            "title": "Your Admin Account Has Been Suspended",
            "message": f"Your admin account has been suspended by {performer_name}."
        }
    }
    
    msg_data = messages.get(action, {
        "title": "Admin Account Update",
        "message": "Your admin account has been updated."
    })
    
    await create_notification(
        user_id=target_admin_id,
        notif_type=f"admin_action_{action}",
        title=msg_data["title"],
        message=msg_data["message"],
        send_email=True
    )

def has_permission(permission: str):
    """FastAPI dependency factory for permission checks"""
    from fastapi import Depends, HTTPException
    from core.auth import get_current_user
    
    async def check(current_user: dict = Depends(get_current_user)):
        if current_user.get("is_admin"):
            return current_user
        rbac = AdminRBACSystem()
        allowed = await rbac.has_permission(current_user["id"], permission)
        if not allowed:
            raise HTTPException(status_code=403, detail=f"Permission '{permission}' required")
        return current_user
    
    return check
