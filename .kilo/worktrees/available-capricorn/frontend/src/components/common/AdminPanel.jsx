import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { SECTORS, formatDate } from '../../lib/utils';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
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
  ShieldCheck,
  ShieldSlash,
  Crown,
  Prohibit,
  CheckCircle,
  XCircle,
  CaretLeft,
  CaretRight,
  Eye,
  Trash,
  ArrowsClockwise,
  Funnel,
  SortAscending,
  SortDescending
} from '@phosphor-icons/react';

// User row component
function UserRow({ user, onAction, onViewDetails }) {
  const { t } = useTranslation();
  const sectorInfo = SECTORS[user.sector] || { name: 'Unknown', color: '#666' };
  
  return (
    <tr className="border-b border-white/5 hover:bg-white/5 transition-colors">
      <td className="py-3 px-4">
        <div className="flex items-center gap-3">
          <div 
            className="w-10 h-10 rounded-full flex items-center justify-center text-white font-medium"
            style={{ backgroundColor: sectorInfo.color }}
          >
            {user.full_name?.charAt(0) || '?'}
          </div>
          <div>
            <p className="text-white font-medium">{user.full_name}</p>
            <p className="text-slate-500 text-sm">{user.email}</p>
          </div>
        </div>
      </td>
      <td className="py-3 px-4">
        <span 
          className="px-2 py-1 rounded text-xs font-medium"
          style={{ backgroundColor: `${sectorInfo.color}20`, color: sectorInfo.color }}
        >
          {t(`sectors.${user.sector}.shortName`, { defaultValue: sectorInfo.shortName || user.sector })}
        </span>
      </td>
      <td className="py-3 px-4 text-slate-300">{user.trust_score || 0}</td>
      <td className="py-3 px-4 text-slate-300">{user.impact_points?.toLocaleString() || 0}</td>
      <td className="py-3 px-4">
        <div className="flex items-center gap-2">
          {user.is_admin && (
            <span className="px-2 py-0.5 bg-purple-500/20 text-purple-400 rounded text-xs font-medium flex items-center gap-1">
              <Crown size={12} /> Admin
            </span>
          )}
          {user.is_verified && (
            <span className="px-2 py-0.5 bg-blue-500/20 text-blue-400 rounded text-xs font-medium flex items-center gap-1">
              <CheckCircle size={12} /> Verified
            </span>
          )}
          {user.is_banned && (
            <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded text-xs font-medium flex items-center gap-1">
              <Prohibit size={12} /> Banned
            </span>
          )}
          {!user.is_admin && !user.is_verified && !user.is_banned && (
            <span className="text-slate-500 text-sm">-</span>
          )}
        </div>
      </td>
      <td className="py-3 px-4 text-slate-400 text-sm">
        {formatDate(user.created_at)}
      </td>
      <td className="py-3 px-4">
        <div className="flex items-center gap-1">
          <button
            onClick={() => onViewDetails(user)}
            className="p-1.5 rounded hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
            title={t('admin.viewDetails')}
          >
            <Eye size={16} />
          </button>
          {!user.is_admin ? (
            <button
              onClick={() => onAction(user.id, 'grant_admin')}
              className="p-1.5 rounded hover:bg-purple-500/20 text-slate-400 hover:text-purple-400 transition-colors"
              title={t('admin.grantAdmin')}
            >
              <ShieldCheck size={16} />
            </button>
          ) : (
            <button
              onClick={() => onAction(user.id, 'revoke_admin')}
              className="p-1.5 rounded hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
              title={t('admin.revokeAdmin')}
            >
              <ShieldSlash size={16} />
            </button>
          )}
          {!user.is_banned ? (
            <button
              onClick={() => onAction(user.id, 'ban')}
              className="p-1.5 rounded hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
              title={t('admin.banUser')}
            >
              <Prohibit size={16} />
            </button>
          ) : (
            <button
              onClick={() => onAction(user.id, 'unban')}
              className="p-1.5 rounded hover:bg-green-500/20 text-slate-400 hover:text-green-400 transition-colors"
              title={t('admin.unbanUser')}
            >
              <ArrowsClockwise size={16} />
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}

// User detail modal
function UserDetailModal({ user, isOpen, onClose, onAction }) {
  const { t } = useTranslation();
  if (!user) return null;
  
  const sectorInfo = SECTORS[user.sector] || { name: 'Unknown', color: '#666' };
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-slate-900 border-white/10 text-white max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-3">
            <div 
              className="w-12 h-12 rounded-full flex items-center justify-center text-white text-lg font-bold"
              style={{ backgroundColor: sectorInfo.color }}
            >
              {user.full_name?.charAt(0) || '?'}
            </div>
            <div>
              <h2 className="text-xl font-semibold">{user.full_name}</h2>
              <p className="text-slate-400 text-sm font-normal">{user.email}</p>
            </div>
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-6 mt-4">
          {/* Status Badges */}
          <div className="flex flex-wrap gap-2">
            {user.is_admin && (
              <span className="px-3 py-1 bg-purple-500/20 text-purple-400 rounded-full text-sm font-medium flex items-center gap-1">
                <Crown size={14} /> Administrator
              </span>
            )}
            {user.is_verified && (
              <span className="px-3 py-1 bg-blue-500/20 text-blue-400 rounded-full text-sm font-medium flex items-center gap-1">
                <CheckCircle size={14} /> Verified
              </span>
            )}
            {user.is_banned && (
              <span className="px-3 py-1 bg-red-500/20 text-red-400 rounded-full text-sm font-medium flex items-center gap-1">
                <Prohibit size={14} /> Banned
              </span>
            )}
          </div>
          
          {/* Stats Grid */}
          <div className="grid grid-cols-3 gap-4">
            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
              <p className="text-2xl font-bold text-amber-400">{user.trust_score || 0}</p>
              <p className="text-slate-400 text-xs">Trust Score</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
              <p className="text-2xl font-bold text-white">{user.impact_points?.toLocaleString() || 0}</p>
              <p className="text-slate-400 text-xs">{t('admin.impactPoints')}</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
              <p className="text-2xl font-bold text-white" style={{ color: sectorInfo.color }}>
                {t(`sectors.${user.sector}.shortName`, { defaultValue: sectorInfo.shortName || user.sector })}
              </p>
              <p className="text-slate-400 text-xs">{t('admin.sector')}</p>
            </div>
          </div>
          
          {/* Activity Stats */}
          {user.activity && (
            <div className="bg-slate-800/50 rounded-lg p-4">
              <h4 className="text-sm font-semibold text-slate-300 mb-3">Activity</h4>
              <div className="grid grid-cols-3 gap-4 text-center">
                <div>
                  <p className="text-lg font-bold text-white">{user.activity.posts}</p>
                  <p className="text-slate-500 text-xs">Posts</p>
                </div>
                <div>
                  <p className="text-lg font-bold text-white">{user.activity.solutions}</p>
                  <p className="text-slate-500 text-xs">Solutions</p>
                </div>
                <div>
                  <p className="text-lg font-bold text-white">{user.activity.connections}</p>
                  <p className="text-slate-500 text-xs">Connections</p>
                </div>
              </div>
            </div>
          )}
          
          {/* Info */}
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-400">User ID</span>
              <span className="text-slate-300 font-mono text-xs">{user.id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Joined</span>
              <span className="text-slate-300">{formatDate(user.created_at)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Membership</span>
              <span className="text-slate-300 capitalize">{user.membership_tier || 'Observer'}</span>
            </div>
          </div>
          
          {/* Actions */}
          <div className="flex gap-2 pt-4 border-t border-white/10">
            {!user.is_admin ? (
              <Button 
                onClick={() => { onAction(user.id, 'grant_admin'); onClose(); }}
                className="flex-1 bg-purple-500/20 hover:bg-purple-500/30 text-purple-400"
              >
                <ShieldCheck size={16} className="mr-2" /> Grant Admin
              </Button>
            ) : (
              <Button 
                onClick={() => { onAction(user.id, 'revoke_admin'); onClose(); }}
                className="flex-1 bg-slate-700 hover:bg-slate-600 text-white"
              >
                <ShieldSlash size={16} className="mr-2" /> Revoke Admin
              </Button>
            )}
            {!user.is_banned ? (
              <Button 
                onClick={() => { onAction(user.id, 'ban'); onClose(); }}
                variant="destructive"
                className="flex-1"
              >
                <Prohibit size={16} className="mr-2" /> Ban User
              </Button>
            ) : (
              <Button 
                onClick={() => { onAction(user.id, 'unban'); onClose(); }}
                className="flex-1 bg-green-500/20 hover:bg-green-500/30 text-green-400"
              >
                <ArrowsClockwise size={16} className="mr-2" /> Unban User
              </Button>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Main Admin Panel component
export function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [sectorFilter, setSectorFilter] = useState('');
  const [adminFilter, setAdminFilter] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState('desc');
  const [selectedUser, setSelectedUser] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const params = {
        page,
        limit: 15,
        sort_by: sortBy,
        sort_order: sortOrder
      };
      if (search) params.search = search;
      if (sectorFilter) params.sector = sectorFilter;
      if (adminFilter === 'admin') params.is_admin_filter = true;
      if (adminFilter === 'non-admin') params.is_admin_filter = false;
      
      const response = await api.get('/admin/users', { params });
      setUsers(response.data.users || []);
      setTotalPages(response.data.pages || 1);
      setTotal(response.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch users:', error);
      toast.error(t('toast.failed_to_load_users'));
    } finally {
      setLoading(false);
    }
  }, [page, search, sectorFilter, adminFilter, sortBy, sortOrder]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const handleSearch = (e) => {
    e.preventDefault();
    setSearch(searchInput);
    setPage(1);
  };

  const handleAction = async (userId, action) => {
    try {
      switch (action) {
        case 'grant_admin':
          await api.post(`/admin/grant/${userId}`);
          toast.success(t('toast.admin_privileges_granted'));
          break;
        case 'revoke_admin':
          await api.post(`/admin/revoke/${userId}`);
          toast.success(t('toast.admin_privileges_revoked'));
          break;
        case 'ban':
          await api.delete(`/admin/users/${userId}`);
          toast.success(t('toast.user_banned'));
          break;
        case 'unban':
          await api.post(`/admin/users/${userId}/unban`);
          toast.success(t('toast.user_unbanned'));
          break;
        default:
          break;
      }
      fetchUsers();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.action_failed'));
    }
  };

  const handleViewDetails = async (user) => {
    try {
      const response = await api.get(`/admin/users/${user.id}`);
      setSelectedUser(response.data);
      setDetailModalOpen(true);
    } catch (error) {
      toast.error(t('toast.failed_to_load_user_details'));
    }
  };

  const toggleSort = (field) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(field);
      setSortOrder('desc');
    }
    setPage(1);
  };

  return (
    <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur-xl border border-white/10 rounded-2xl">
      {/* Header */}
      <div className="p-6 border-b border-white/10">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <Users className="text-amber-400" />
            User Management
            <span className="text-sm font-normal text-slate-400">({total} users)</span>
          </h3>
        </div>
        
        {/* Filters */}
        <div className="flex flex-wrap gap-3">
          <form onSubmit={handleSearch} className="flex-1 min-w-[200px]">
            <div className="relative">
              <MagnifyingGlass className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <Input
                placeholder={t('admin.searchPlaceholder')}
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                className="pl-10 bg-slate-800/50 border-white/10 text-white"
              />
            </div>
          </form>
          
          <Select value={sectorFilter} onValueChange={(v) => { setSectorFilter(v === 'all' ? '' : v); setPage(1); }}>
            <SelectTrigger className="w-[150px] bg-slate-800/50 border-white/10 text-white">
              <Funnel size={16} className="mr-2 text-slate-400" />
              <SelectValue placeholder={t('admin.sectorPlaceholder')} />
            </SelectTrigger>
            <SelectContent className="bg-slate-800 border-white/10">
              <SelectItem value="all">{t('admin.allSectors')}</SelectItem>
              {Object.entries(SECTORS).map(([key, info]) => (
                <SelectItem key={key} value={key}>{t(`sectors.${key}.shortName`, { defaultValue: info.shortName })}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          
          <Select value={adminFilter} onValueChange={(v) => { setAdminFilter(v === 'all' ? '' : v); setPage(1); }}>
            <SelectTrigger className="w-[150px] bg-slate-800/50 border-white/10 text-white">
              <ShieldCheck size={16} className="mr-2 text-slate-400" />
              <SelectValue placeholder={t('admin.rolePlaceholder')} />
            </SelectTrigger>
            <SelectContent className="bg-slate-800 border-white/10">
              <SelectItem value="all">{t('admin.allRoles')}</SelectItem>
              <SelectItem value="admin">{t('admin.adminsOnly')}</SelectItem>
              <SelectItem value="non-admin">{t('admin.nonAdmins')}</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
      
      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/10 text-left">
              <th className="py-3 px-4 text-slate-400 font-medium text-sm">User</th>
              <th className="py-3 px-4 text-slate-400 font-medium text-sm">Sector</th>
              <th 
                className="py-3 px-4 text-slate-400 font-medium text-sm cursor-pointer hover:text-white"
                onClick={() => toggleSort('trust_score')}
              >
                <span className="flex items-center gap-1">
                  Trust
                  {sortBy === 'trust_score' && (sortOrder === 'desc' ? <SortDescending size={14} /> : <SortAscending size={14} />)}
                </span>
              </th>
              <th 
                className="py-3 px-4 text-slate-400 font-medium text-sm cursor-pointer hover:text-white"
                onClick={() => toggleSort('impact_points')}
              >
                <span className="flex items-center gap-1">
                  Points
                  {sortBy === 'impact_points' && (sortOrder === 'desc' ? <SortDescending size={14} /> : <SortAscending size={14} />)}
                </span>
              </th>
              <th className="py-3 px-4 text-slate-400 font-medium text-sm">Status</th>
              <th 
                className="py-3 px-4 text-slate-400 font-medium text-sm cursor-pointer hover:text-white"
                onClick={() => toggleSort('created_at')}
              >
                <span className="flex items-center gap-1">
                  Joined
                  {sortBy === 'created_at' && (sortOrder === 'desc' ? <SortDescending size={14} /> : <SortAscending size={14} />)}
                </span>
              </th>
              <th className="py-3 px-4 text-slate-400 font-medium text-sm">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="py-12 text-center">
                  <div className="w-8 h-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin mx-auto" />
                </td>
              </tr>
            ) : users.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-12 text-center text-slate-400">
                  No users found
                </td>
              </tr>
            ) : (
              users.map((user) => (
                <UserRow 
                  key={user.id} 
                  user={user} 
                  onAction={handleAction}
                  onViewDetails={handleViewDetails}
                />
              ))
            )}
          </tbody>
        </table>
      </div>
      
      {/* Pagination */}
      {totalPages > 1 && (
        <div className="p-4 border-t border-white/10 flex items-center justify-between">
          <p className="text-slate-400 text-sm">
            Page {page} of {totalPages}
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="bg-transparent border-white/10 text-white hover:bg-white/10"
            >
              <CaretLeft size={16} />
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="bg-transparent border-white/10 text-white hover:bg-white/10"
            >
              <CaretRight size={16} />
            </Button>
          </div>
        </div>
      )}
      
      {/* User Detail Modal */}
      <UserDetailModal
        user={selectedUser}
        isOpen={detailModalOpen}
        onClose={() => setDetailModalOpen(false)}
        onAction={handleAction}
      />
    </div>
  );
}

export default AdminPanel;
