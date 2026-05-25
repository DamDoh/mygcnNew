import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import {
  Users,
  MagnifyingGlass,
  Plus,
  Trash,
  PencilSimple,
  CheckCircle,
  XCircle,
  ShieldCheck,
  Crown,
  Gear,
  ArrowLeft,
  ArrowRight,
  Funnel,
  Export
} from '@phosphor-icons/react';

// Permission categories
const PERMISSION_CATEGORIES = {
  user: {
    label: 'User Management',
    permissions: [
      { value: 'user:view', label: 'View Users' },
      { value: 'user:create', label: 'Create Users' },
      { value: 'user:edit', label: 'Edit Users' },
      { value: 'user:delete', label: 'Delete Users' },
      { value: 'user:ban', label: 'Ban Users' },
      { value: 'user:verify', label: 'Verify Users' },
    ]
  },
  content: {
    label: 'Content Management',
    permissions: [
      { value: 'content:view', label: 'View Content' },
      { value: 'content:delete', label: 'Delete Content' },
      { value: 'content:hide', label: 'Hide Content' },
      { value: 'content:feature', label: 'Feature Content' },
    ]
  },
  moderation: {
    label: 'Moderation',
    permissions: [
      { value: 'moderation:view', label: 'View Reports' },
      { value: 'moderation:edit', label: 'Edit Moderation' },
      { value: 'moderation:action', label: 'Take Action' },
    ]
  },
  analytics: {
    label: 'Analytics',
    permissions: [
      { value: 'analytics:view', label: 'View Analytics' },
      { value: 'analytics:export', label: 'Export Data' },
      { value: 'analytics:reports', label: 'Access Reports' },
    ]
  },
  settings: {
    label: 'System Settings',
    permissions: [
      { value: 'settings:view', label: 'View Settings' },
      { value: 'settings:edit', label: 'Edit Settings' },
      { value: 'settings:api_config', label: 'API Config' },
      { value: 'settings:security', label: 'Security Settings' },
    ]
  },
  admin: {
    label: 'Admin Management',
    permissions: [
      { value: 'admin:view', label: 'View Admins' },
      { value: 'admin:create', label: 'Create Admins' },
      { value: 'admin:edit', label: 'Edit Admins' },
      { value: 'admin:delete', label: 'Delete Admins' },
      { value: 'admin:roles', label: 'Manage Roles' },
      { value: 'admin:assign', label: 'Assign Roles' },
    ]
  },
  role: {
    label: 'Role Management',
    permissions: [
      { value: 'role:view', label: 'View Roles' },
      { value: 'role:create', label: 'Create Roles' },
      { value: 'role:edit', label: 'Edit Roles' },
      { value: 'role:delete', label: 'Delete Roles' },
    ]
  },
  audit: {
    label: 'Audit',
    permissions: [
      { value: 'audit:view', label: 'View Logs' },
      { value: 'audit:export', label: 'Export Logs' },
      { value: 'audit:manage', label: 'Manage Retention' },
    ]
  }
};

// Built-in system roles
const SYSTEM_ROLES = {
  super_admin: {
    name: 'Super Admin',
    description: 'Full platform access with all permissions',
    is_system: true
  },
  admin: {
    name: 'Admin',
    description: 'Platform administrator with management access',
    is_system: true
  },
  moderator: {
    name: 'Moderator',
    description: 'Content moderation and user management',
    is_system: true
  },
  analyst: {
    name: 'Analyst',
    description: 'Analytics and reporting access',
    is_system: true
  },
  viewer: {
    name: 'Viewer',
    description: 'Read-only access to platform data',
    is_system: true
  }
};

// Role row component
function RoleRow({ role, onEdit, onDelete, onViewAdmins }) {
  const { t } = useTranslation();
  const isSystem = role.is_system || SYSTEM_ROLES[role.role_id];
  
  return (
    <tr className="border-b border-white/5 hover:bg-white/5 transition-colors">
      <td className="py-4 px-4">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
            isSystem 
              ? 'bg-gradient-to-br from-purple-500/20 to-purple-600/10 border border-purple-500/30' 
              : 'bg-slate-700/50 border border-slate-600/50'
          }`}>
            <ShieldCheck size={20} className={isSystem ? 'text-purple-400' : 'text-slate-400'} />
          </div>
          <div>
            <p className="text-white font-medium flex items-center gap-2">
              {role.name}
              {isSystem && (
                <span className="px-1.5 py-0.5 bg-purple-500/20 text-purple-400 rounded text-xs">System</span>
              )}
            </p>
            <p className="text-slate-500 text-sm">{role.role_id}</p>
          </div>
        </div>
      </td>
      <td className="py-4 px-4 text-slate-300 max-w-xs">
        <p className="truncate">{role.description || 'No description'}</p>
      </td>
      <td className="py-4 px-4">
        <div className="flex flex-wrap gap-1">
          {role.permissions?.slice(0, 3).map((perm) => (
            <span key={perm} className="px-2 py-0.5 bg-slate-700/50 text-slate-400 rounded text-xs">
              {perm.split(':')[1]}
            </span>
          ))}
          {role.permissions?.length > 3 && (
            <span className="px-2 py-0.5 bg-slate-700/50 text-slate-400 rounded text-xs">
              +{role.permissions.length - 3}
            </span>
          )}
        </div>
      </td>
      <td className="py-4 px-4">
        {role.created_by ? (
          <span className="text-slate-400 text-sm">{role.created_by}</span>
        ) : (
          <span className="text-slate-500 text-sm">System</span>
        )}
      </td>
      <td className="py-4 px-4">
        <div className="flex items-center gap-2">
          <button
            onClick={() => onViewAdmins(role)}
            className="p-1.5 rounded hover:bg-blue-500/20 text-slate-400 hover:text-blue-400 transition-colors"
            title="View assigned admins"
          >
            <Users size={16} />
          </button>
          {!isSystem && (
            <>
              <button
                onClick={() => onEdit(role)}
                className="p-1.5 rounded hover:bg-amber-500/20 text-slate-400 hover:text-amber-400 transition-colors"
                title="Edit role"
              >
                <PencilSimple size={16} />
              </button>
              <button
                onClick={() => onDelete(role)}
                className="p-1.5 rounded hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
                title="Delete role"
              >
                <Trash size={16} />
              </button>
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

// Admin assignment row
function AdminRow({ admin, onRemoveRole }) {
  const { t } = useTranslation();
  
  return (
    <tr className="border-b border-white/5 hover:bg-white/5 transition-colors">
      <td className="py-3 px-4">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-amber-500/20 to-amber-600/10 flex items-center justify-center">
            <span className="text-amber-400 text-sm font-medium">
              {admin.full_name?.charAt(0) || '?'}
            </span>
          </div>
          <div>
            <p className="text-white font-medium">{admin.full_name}</p>
            <p className="text-slate-500 text-xs">{admin.email}</p>
          </div>
        </div>
      </td>
      <td className="py-3 px-4">
        <span className={`px-2 py-1 rounded text-xs font-medium ${
          admin.is_super_admin 
            ? 'bg-purple-500/20 text-purple-400' 
            : 'bg-blue-500/20 text-blue-400'
        }`}>
          {admin.is_super_admin ? 'Super Admin' : 'Admin'}
        </span>
      </td>
      <td className="py-3 px-4 text-slate-400 text-sm">
        {admin.is_active ? 'Active' : 'Inactive'}
      </td>
      <td className="py-3 px-4">
        <button
          onClick={() => onRemoveRole(admin.admin_id)}
          className="p-1.5 rounded hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
        >
          <XCircle size={16} />
        </button>
      </td>
    </tr>
  );
}

// Main Role Management Component
export function RoleManagementPanel() {
  const { t } = useTranslation();
  const [roles, setRoles] = useState([]);
  const [admins, setAdmins] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [roleModalOpen, setRoleModalOpen] = useState(false);
  const [adminModalOpen, setAdminModalOpen] = useState(false);
  const [selectedRole, setSelectedRole] = useState(null);
  const [editingRole, setEditingRole] = useState(null);
  const [formData, setFormData] = useState({
    role_id: '',
    name: '',
    description: '',
    permissions: [],
    inherited_from: ''
  });

  const fetchData = useCallback(async () => {
    try {
      const [rolesRes, adminsRes] = await Promise.all([
        api.get('/rbac/roles'),
        api.get('/rbac/admins')
      ]);
      setRoles(rolesRes.data || []);
      setAdmins(adminsRes.data || []);
    } catch (error) {
      console.error('Failed to fetch roles:', error);
      toast.error(t('toast.failed_to_load_role_data'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const filteredRoles = roles.filter(role =>
    role.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    role.role_id?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const handleOpenCreate = () => {
    setEditingRole(null);
    setFormData({
      role_id: '',
      name: '',
      description: '',
      permissions: [],
      inherited_from: ''
    });
    setRoleModalOpen(true);
  };

  const handleEditRole = (role) => {
    setEditingRole(role);
    setFormData({
      role_id: role.role_id,
      name: role.name,
      description: role.description || '',
      permissions: role.permissions || [],
      inherited_from: role.inherited_from || ''
    });
    setRoleModalOpen(true);
  };

  const handleDeleteRole = async (role) => {
    if (!confirm(`Delete role "${role.name}"? This action cannot be undone.`)) return;
    
    try {
      await api.delete(`/rbac/roles/${role.role_id}`);
      toast.success(t('toast.role_deleted_successfully'));
      fetchData();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_role'));
    }
  };

  const handleViewAdmins = (role) => {
    setSelectedRole(role);
    setAdminModalOpen(true);
  };

  const handleSaveRole = async () => {
    try {
      if (editingRole) {
        await api.put(`/rbac/roles/${editingRole.role_id}`, {
          name: formData.name,
          description: formData.description,
          permissions: formData.permissions
        });
        toast.success(t('toast.role_updated_successfully'));
      } else {
        await api.post('/rbac/roles', formData);
        toast.success(t('toast.role_created_successfully'));
      }
      setRoleModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_role'));
    }
  };

  const togglePermission = (permission) => {
    setFormData(prev => ({
      ...prev,
      permissions: prev.permissions.includes(permission)
        ? prev.permissions.filter(p => p !== permission)
        : [...prev.permissions, permission]
    }));
  };

  const selectAllInCategory = (category) => {
    const perms = PERMISSION_CATEGORIES[category].permissions.map(p => p.value);
    const allSelected = perms.every(p => formData.permissions.includes(p));
    
    setFormData(prev => ({
      ...prev,
      permissions: allSelected
        ? prev.permissions.filter(p => !perms.includes(p))
        : [...new Set([...prev.permissions, ...perms])]
    }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Role Management</h2>
          <p className="text-slate-400 text-sm">Manage roles and permissions for admin access control</p>
        </div>
        <Button
          onClick={handleOpenCreate}
          className="bg-amber-500 hover:bg-amber-400 text-slate-900"
        >
          <Plus size={18} className="mr-2" />
          Create Role
        </Button>
      </div>

      {/* Search */}
      <div className="relative">
        <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <Input
          placeholder="Search roles..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="pl-10 bg-slate-800/50 border-slate-700 text-white"
        />
      </div>

      {/* Roles Table */}
      <div className="bg-slate-800/30 rounded-xl border border-white/10 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-800/50 border-b border-white/10">
              <tr>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Role</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Description</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Permissions</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Created By</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredRoles.length > 0 ? (
                filteredRoles.map((role) => (
                  <RoleRow
                    key={role.role_id}
                    role={role}
                    onEdit={handleEditRole}
                    onDelete={handleDeleteRole}
                    onViewAdmins={handleViewAdmins}
                  />
                ))
              ) : (
                <tr>
                  <td colSpan="5" className="py-8 text-center text-slate-500">
                    No roles found
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create/Edit Role Modal */}
      <Dialog open={roleModalOpen} onOpenChange={setRoleModalOpen}>
        <DialogContent className="bg-slate-900 border-slate-700 max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="text-white">
              {editingRole ? 'Edit Role' : 'Create New Role'}
            </DialogTitle>
            <DialogDescription className="text-slate-400">
              {editingRole 
                ? 'Modify role permissions and settings'
                : 'Define a new role with specific permissions'}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-slate-400 text-sm mb-1 block">Role ID</label>
                <Input
                  value={formData.role_id}
                  onChange={(e) => setFormData({ ...formData, role_id: e.target.value })}
                  placeholder="e.g., content_manager"
                  disabled={!!editingRole}
                  className="bg-slate-800/50 border-slate-700 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400 text-sm mb-1 block">Role Name</label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., Content Manager"
                  className="bg-slate-800/50 border-slate-700 text-white"
                />
              </div>
            </div>
            
            <div>
              <label className="text-slate-400 text-sm mb-1 block">Description</label>
              <Input
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="Describe the role's purpose"
                className="bg-slate-800/50 border-slate-700 text-white"
              />
            </div>

            <div>
              <label className="text-slate-400 text-sm mb-2 block">Permissions</label>
              <div className="space-y-4">
                {Object.entries(PERMISSION_CATEGORIES).map(([category, { label, permissions }]) => (
                  <div key={category} className="bg-slate-800/30 rounded-lg p-4 border border-white/5">
                    <div className="flex items-center justify-between mb-3">
                      <h4 className="text-white font-medium">{label}</h4>
                      <button
                        onClick={() => selectAllInCategory(category)}
                        className="text-xs text-amber-400 hover:text-amber-300"
                      >
                        Select All
                      </button>
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                      {permissions.map((perm) => (
                        <label
                          key={perm.value}
                          className={`flex items-center gap-2 p-2 rounded cursor-pointer transition-colors ${
                            formData.permissions.includes(perm.value)
                              ? 'bg-amber-500/10 border border-amber-500/30'
                              : 'bg-slate-800/50 border border-transparent hover:border-slate-600'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={formData.permissions.includes(perm.value)}
                            onChange={() => togglePermission(perm.value)}
                            className="sr-only"
                          />
                          <div className={`w-4 h-4 rounded border flex items-center justify-center ${
                            formData.permissions.includes(perm.value)
                              ? 'bg-amber-500 border-amber-500'
                              : 'border-slate-500'
                          }`}>
                            {formData.permissions.includes(perm.value) && (
                              <CheckCircle size={12} className="text-slate-900" />
                            )}
                          </div>
                          <span className="text-sm text-slate-300">{perm.label}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setRoleModalOpen(false)}
              className="border-slate-700 text-slate-300"
            >
              Cancel
            </Button>
            <Button
              onClick={handleSaveRole}
              className="bg-amber-500 hover:bg-amber-400 text-slate-900"
            >
              {editingRole ? 'Save Changes' : 'Create Role'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Admins Modal */}
      <Dialog open={adminModalOpen} onOpenChange={setAdminModalOpen}>
        <DialogContent className="bg-slate-900 border-slate-700 max-w-lg">
          <DialogHeader>
            <DialogTitle className="text-white">
              Admins with {selectedRole?.name}
            </DialogTitle>
            <DialogDescription className="text-slate-400">
              View admins assigned to this role
            </DialogDescription>
          </DialogHeader>
          
          <div className="max-h-96 overflow-y-auto">
            {admins.filter(a => a.role_id === selectedRole?.role_id).length > 0 ? (
              <table className="w-full">
                <tbody>
                  {admins
                    .filter(a => a.role_id === selectedRole?.role_id)
                    .map((admin) => (
                      <AdminRow key={admin.admin_id} admin={admin} />
                    ))}
                </tbody>
              </table>
            ) : (
              <p className="text-center text-slate-500 py-8">No admins assigned to this role</p>
            )}
          </div>

          <DialogFooter>
            <Button
              onClick={() => setAdminModalOpen(false)}
              className="bg-slate-700 hover:bg-slate-600 text-white"
            >
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default RoleManagementPanel;