import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../lib/api';

// Create context
const RBACContext = createContext(null);

// Permission definitions
export const PERMISSIONS = {
  // User management
  USER_VIEW: 'user:view',
  USER_CREATE: 'user:create',
  USER_EDIT: 'user:edit',
  USER_DELETE: 'user:delete',
  USER_BAN: 'user:ban',
  USER_VERIFY: 'user:verify',
  
  // Content management
  CONTENT_VIEW: 'content:view',
  CONTENT_DELETE: 'content:delete',
  CONTENT_HIDE: 'content:hide',
  CONTENT_FEATURE: 'content:feature',
  
  // Moderation
  MODERATION_VIEW: 'moderation:view',
  MODERATION_EDIT: 'moderation:edit',
  MODERATION_ACTION: 'moderation:action',
  
  // Analytics
  ANALYTICS_VIEW: 'analytics:view',
  ANALYTICS_EXPORT: 'analytics:export',
  ANALYTICS_REPORTS: 'analytics:reports',
  
  // Settings
  SETTINGS_VIEW: 'settings:view',
  SETTINGS_EDIT: 'settings:edit',
  SETTINGS_API_CONFIG: 'settings:api_config',
  SETTINGS_SECURITY: 'settings:security',
  
  // Admin management
  ADMIN_VIEW: 'admin:view',
  ADMIN_CREATE: 'admin:create',
  ADMIN_EDIT: 'admin:edit',
  ADMIN_DELETE: 'admin:delete',
  ADMIN_ROLES: 'admin:roles',
  ADMIN_ASSIGN: 'admin:assign',
  
  // Role management
  ROLE_VIEW: 'role:view',
  ROLE_CREATE: 'role:create',
  ROLE_EDIT: 'role:edit',
  ROLE_DELETE: 'role:delete',
  
  // Audit
  AUDIT_VIEW: 'audit:view',
  AUDIT_EXPORT: 'audit:export',
  AUDIT_MANAGE: 'audit:manage',
};

// Role to permissions mapping (defaults)
const ROLE_PERMISSIONS = {
  super_admin: Object.values(PERMISSIONS),
  admin: [
    PERMISSIONS.USER_VIEW,
    PERMISSIONS.USER_EDIT,
    PERMISSIONS.USER_BAN,
    PERMISSIONS.USER_VERIFY,
    PERMISSIONS.CONTENT_VIEW,
    PERMISSIONS.CONTENT_DELETE,
    PERMISSIONS.CONTENT_HIDE,
    PERMISSIONS.MODERATION_VIEW,
    PERMISSIONS.MODERATION_ACTION,
    PERMISSIONS.ANALYTICS_VIEW,
    PERMISSIONS.SETTINGS_VIEW,
    PERMISSIONS.AUDIT_VIEW,
  ],
  moderator: [
    PERMISSIONS.USER_VIEW,
    PERMISSIONS.CONTENT_VIEW,
    PERMISSIONS.CONTENT_DELETE,
    PERMISSIONS.CONTENT_HIDE,
    PERMISSIONS.MODERATION_VIEW,
    PERMISSIONS.MODERATION_ACTION,
  ],
  analyst: [
    PERMISSIONS.USER_VIEW,
    PERMISSIONS.CONTENT_VIEW,
    PERMISSIONS.ANALYTICS_VIEW,
    PERMISSIONS.ANALYTICS_EXPORT,
    PERMISSIONS.ANALYTICS_REPORTS,
    PERMISSIONS.AUDIT_VIEW,
    PERMISSIONS.AUDIT_EXPORT,
  ],
  viewer: [
    PERMISSIONS.USER_VIEW,
    PERMISSIONS.CONTENT_VIEW,
  ],
};

// RBAC Provider Component
export function RBACProvider({ children }) {
  const [loading, setLoading] = useState(true);
  const [userRole, setUserRole] = useState(null);
  const [permissions, setPermissions] = useState([]);
  const [isAdmin, setIsAdmin] = useState(false);
  const [isSuperAdmin, setIsSuperAdmin] = useState(false);

  const fetchPermissions = useCallback(async () => {
    try {
      // Try to get admin info from API
      const response = await api.get('/rbac/my-permissions');
      const data = response.data;
      
      setUserRole(data.role);
      setPermissions(data.permissions || []);
      setIsAdmin(data.is_admin || false);
      setIsSuperAdmin(data.is_super_admin || false);
    } catch (error) {
      // If API fails, check local storage for cached permissions
      const cachedRole = localStorage.getItem('admin_role');
      if (cachedRole) {
        setUserRole(cachedRole);
        setPermissions(ROLE_PERMISSIONS[cachedRole] || []);
        setIsAdmin(cachedRole !== 'viewer');
        setIsSuperAdmin(cachedRole === 'super_admin');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPermissions();
  }, [fetchPermissions]);

  // Check if user has a specific permission
  const hasPermission = useCallback((permission) => {
    if (isSuperAdmin) return true;
    return permissions.includes(permission);
  }, [permissions, isSuperAdmin]);

  // Check if user has any of the given permissions
  const hasAnyPermission = useCallback((perms) => {
    if (isSuperAdmin) return true;
    return perms.some(perm => permissions.includes(perm));
  }, [permissions, isSuperAdmin]);

  // Check if user has all of the given permissions
  const hasAllPermissions = useCallback((perms) => {
    if (isSuperAdmin) return true;
    return perms.every(perm => permissions.includes(perm));
  }, [permissions, isSuperAdmin]);

  // Check if user has admin access
  const isAdminUser = useCallback(() => {
    return isAdmin;
  }, [isAdmin]);

  // Check if user has super admin access
  const isSuperAdminUser = useCallback(() => {
    return isSuperAdmin;
  }, [isSuperAdmin]);

  // Refresh permissions
  const refreshPermissions = useCallback(() => {
    fetchPermissions();
  }, [fetchPermissions]);

  const value = {
    loading,
    userRole,
    permissions,
    isAdmin,
    isSuperAdmin,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    isAdminUser,
    isSuperAdminUser,
    refreshPermissions,
    PERMISSIONS,
  };

  return (
    <RBACContext.Provider value={value}>
      {children}
    </RBACContext.Provider>
  );
}

// Hook to use RBAC context
export function useRBAC() {
  const context = useContext(RBACContext);
  if (!context) {
    throw new Error('useRBAC must be used within an RBACProvider');
  }
  return context;
}

// Higher-order component for permission-based rendering
export function withPermission(PermissionComponent, requiredPermission, fallback = null) {
  return function PermissionWrapper(props) {
    const { hasPermission, loading, isSuperAdmin } = useRBAC();
    
    if (loading) {
      return null;
    }
    
    if (hasPermission(requiredPermission) || isSuperAdmin) {
      return <PermissionComponent {...props} />;
    }
    
    return fallback;
  };
}

// Render prop component for conditional rendering based on permissions
export function HasPermission({ permission, children, fallback = null }) {
  const { hasPermission, loading, isSuperAdmin } = useRBAC();
  
  if (loading) {
    return null;
  }
  
  if (hasPermission(permission) || isSuperAdmin) {
    return typeof children === 'function' ? children() : children;
  }
  
  return fallback;
}

// Render prop component for checking any permission
export function HasAnyPermission({ permissions, children, fallback = null }) {
  const { hasAnyPermission, loading, isSuperAdmin } = useRBAC();
  
  if (loading) {
    return null;
  }
  
  if (hasAnyPermission(permissions) || isSuperAdmin) {
    return typeof children === 'function' ? children() : children;
  }
  
  return fallback;
}

// Render prop component for checking all permissions
export function HasAllPermissions({ permissions, children, fallback = null }) {
  const { hasAllPermissions, loading, isSuperAdmin } = useRBAC();
  
  if (loading) {
    return null;
  }
  
  if (hasAllPermissions(permissions) || isSuperAdmin) {
    return typeof children === 'function' ? children() : children;
  }
  
  return fallback;
}

// Component to hide content based on admin status
export function AdminOnly({ children, fallback = null }) {
  const { isAdminUser, loading } = useRBAC();
  
  if (loading) {
    return null;
  }
  
  if (isAdminUser()) {
    return children;
  }
  
  return fallback;
}

// Component to hide content based on super admin status
export function SuperAdminOnly({ children, fallback = null }) {
  const { isSuperAdminUser, loading } = useRBAC();
  
  if (loading) {
    return null;
  }
  
  if (isSuperAdminUser()) {
    return children;
  }
  
  return fallback;
}

export default RBACContext;