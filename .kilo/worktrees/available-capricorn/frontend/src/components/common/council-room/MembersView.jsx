import React, { useState, useMemo, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { UserAvatar } from '../UserAvatar';
import { SectorBadge } from '../SectorBadge';
import api from '../../../lib/api';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Label } from '../../ui/label';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../../ui/select';
import {
  Crown,
  UserCircleGear,
  Lightbulb,
  HandPalm,
  Eye,
  Plus,
  UserPlus,
  MagnifyingGlass,
  X,
  Trophy
} from '@phosphor-icons/react';

export const getRoleConfig = (t) => ({
  leader: { name: t('councilRooms.roles.leader'), icon: Crown, color: 'text-amber-600 bg-amber-50' },
  facilitator: { name: t('councilRooms.roles.facilitator'), icon: UserCircleGear, color: 'text-purple-600 bg-purple-50' },
  expert: { name: t('councilRooms.roles.expert'), icon: Lightbulb, color: 'text-blue-600 bg-blue-50' },
  contributor: { name: t('councilRooms.roles.contributor'), icon: HandPalm, color: 'text-green-600 bg-green-50' },
  observer: { name: t('councilRooms.roles.observer'), icon: Eye, color: 'text-slate-600 bg-slate-50' }
});

// Pre-compute non-leader roles for select options
const getNonLeaderRoles = (t) => Object.entries(getRoleConfig(t)).filter(([key]) => key !== 'leader');

/**
 * MembersView - Displays council room members with role management and add member functionality
 */
export const MembersView = ({ members, memberDetails, isLeader, roomId, onUpdate }) => {
  const { t } = useTranslation();
  const ROLE_CONFIG = getRoleConfig(t);
  const NON_LEADER_ROLES = getNonLeaderRoles(t);
  const [changingRole, setChangingRole] = useState(null);
  const [addMemberOpen, setAddMemberOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [selectedRole, setSelectedRole] = useState('contributor');
  const [adding, setAdding] = useState(false);
  const [memberAchievements, setMemberAchievements] = useState({});

  // Fetch achievements for members
  useEffect(() => {
    const fetchMemberAchievements = async () => {
      if (!members || members.length === 0) return;
      
      const achievementsMap = {};
      for (const member of members.slice(0, 10)) {
        try {
          const response = await api.get(`/engagement/achievements/user/${member.user_id}`);
          achievementsMap[member.user_id] = response.data.achievements || [];
        } catch (error) {
          achievementsMap[member.user_id] = [];
        }
      }
      setMemberAchievements(achievementsMap);
    };
    
    fetchMemberAchievements();
  }, [members]);

  // Memoize member details lookup map for O(1) access
  const memberDetailsMap = useMemo(() => {
    if (!memberDetails) return new Map();
    return new Map(memberDetails.map(u => [u.id, u]));
  }, [memberDetails]);

  // Get existing member IDs to filter out
  const existingMemberIds = useMemo(() => {
    return new Set(members?.map(m => m.user_id) || []);
  }, [members]);

  const handleRoleChange = async (userId, newRole) => {
    try {
      await api.patch(`/council-rooms/${roomId}/members/${userId}/role`, { role: newRole });
      toast.success(t('councilRooms.team.roleUpdated'));
      onUpdate();
    } catch (error) {
      toast.error(t('councilRooms.team.failedToUpdateRole'));
    } finally {
      setChangingRole(null);
    }
  };

  const handleSearchUsers = async (query) => {
    setSearchQuery(query);
    if (query.length < 2) {
      setSearchResults([]);
      return;
    }
    
    setSearching(true);
    try {
      const response = await api.get(`/search?q=${encodeURIComponent(query)}&type=users&limit=10`);
      // Filter out existing members
      const results = (response.data.results || []).filter(
        user => !existingMemberIds.has(user.id)
      );
      setSearchResults(results);
    } catch (error) {
      console.error('Search failed:', error);
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  };

  const handleAddMember = async () => {
    if (!selectedUser) {
      toast.error(t('toast.please_select_a_user_to_add'));
      return;
    }
    
    setAdding(true);
    try {
      await api.post(`/council-rooms/${roomId}/members`, {
        user_id: selectedUser.id,
        role: selectedRole
      });
      toast.success(`${selectedUser.full_name || t('toast.user')} added to the council room`);
      setAddMemberOpen(false);
      setSelectedUser(null);
      setSelectedRole('contributor');
      setSearchQuery('');
      setSearchResults([]);
      onUpdate();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_add_member'));
    } finally {
      setAdding(false);
    }
  };

  const handleRemoveMember = async (userId, userName) => {
    if (!confirm(`Remove ${userName || 'this user'} from the council room?`)) {
      return;
    }
    
    try {
      await api.delete(`/council-rooms/${roomId}/members/${userId}`);
      toast.success(t('toast.member_removed'));
      onUpdate();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_remove_member'));
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200">
      {/* Header with Add Member button */}
      <div className="p-4 border-b border-slate-100 flex items-center justify-between">
        <h3 className="font-semibold text-slate-900">
          {t('councilRooms.team.title')} ({members?.length || 0})
        </h3>
        {isLeader && (
          <Dialog open={addMemberOpen} onOpenChange={setAddMemberOpen}>
            <DialogTrigger asChild>
              <Button size="sm" className="btn-primary">
                <UserPlus size={16} className="mr-1" />
                {t('councilRooms.team.addMember') || 'Add Member'}
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{t('councilRooms.team.addMemberTitle') || 'Add Member to Council Room'}</DialogTitle>
              </DialogHeader>
              
              <div className="space-y-4">
                {/* Search Input */}
                <div>
                  <Label className="text-sm font-medium">{t('councilRooms.team.searchUser') || 'Search User'}</Label>
                  <div className="relative">
                    <MagnifyingGlass size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      value={searchQuery}
                      onChange={(e) => handleSearchUsers(e.target.value)}
                      placeholder={t('councilRooms.team.searchPlaceholder') || 'Search by name or email...'}
                      className="pl-9"
                    />
                  </div>
                </div>
                
                {/* Search Results */}
                {searchResults.length > 0 && (
                  <div className="border border-slate-200 rounded-lg max-h-48 overflow-y-auto">
                    {searchResults.map(user => (
                      <div
                        key={user.id}
                        onClick={() => setSelectedUser(user)}
                        className={`p-3 flex items-center gap-3 cursor-pointer hover:bg-slate-50 ${
                          selectedUser?.id === user.id ? 'bg-blue-50 border-l-2 border-blue-500' : ''
                        }`}
                      >
                        <UserAvatar user={user} size="small" />
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-slate-900 truncate">{user.full_name || 'Unknown'}</p>
                          {user.headline && (
                            <p className="text-xs text-slate-500 truncate">{user.headline}</p>
                          )}
                        </div>
                        {selectedUser?.id === user.id && (
                          <span className="text-blue-600 text-sm">{t('common.selected')}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
                
                {searching && (
                  <div className="text-center py-2 text-slate-500">
                    Searching...
                  </div>
                )}
                
                {searchQuery.length >= 2 && searchResults.length === 0 && !searching && (
                  <div className="text-center py-2 text-slate-500">
                    No users found. Try a different search term.
                  </div>
                )}
                
                {/* Role Selection */}
                <div>
                  <Label className="text-sm font-medium">{t('councilRooms.team.assignRole') || 'Assign Role'}</Label>
                  <Select value={selectedRole} onValueChange={setSelectedRole}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {NON_LEADER_ROLES.map(([key, config]) => (
                        <SelectItem key={key} value={key}>
                          <div className="flex items-center gap-2">
                            <config.icon size={14} />
                            {config.name}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                {/* Selected User Preview */}
                {selectedUser && (
                  <div className="bg-slate-50 rounded-lg p-3 flex items-center gap-3">
                    <UserAvatar user={selectedUser} size="medium" />
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{selectedUser.full_name || 'Unknown'}</p>
                      <p className="text-sm text-slate-500">{selectedUser.email || 'No email'}</p>
                    </div>
                    <button
                      onClick={() => setSelectedUser(null)}
                      className="text-slate-400 hover:text-slate-600"
                    >
                      <X size={18} />
                    </button>
                  </div>
                )}
                
                {/* Add Button */}
                <Button
                  onClick={handleAddMember}
                  disabled={!selectedUser || adding}
                  className="w-full btn-primary"
                >
                  {adding ? t('councilRooms.team.adding') || 'Adding...' : t('councilRooms.team.addToRoom') || 'Add to Council Room'}
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        )}
      </div>
      
      {/* Members List */}
      <div className="divide-y divide-slate-100">
        {members?.map((member) => {
          const details = memberDetailsMap.get(member.user_id);
          const roleConfig = ROLE_CONFIG[member.role] || ROLE_CONFIG.contributor;
          const RoleIcon = roleConfig.icon;
          
          return (
            <div key={member.user_id} className="p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <UserAvatar user={details} size="medium" />
                <div>
                  <p className="font-medium text-slate-900">{details?.full_name || t('councilRooms.team.unknown')}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${roleConfig.color}`}>
                      <RoleIcon size={12} />
                      {roleConfig.name}
                    </span>
                    {details?.sector && <SectorBadge sector={details.sector} size="small" />}
                  </div>
                </div>
              </div>
              
              {/* Actions for Leaders */}
              <div className="flex items-center gap-2">
                {/* Role Change Dropdown */}
                {isLeader && member.role !== 'leader' && (
                  <Select
                    value={member.role}
                    onValueChange={(value) => handleRoleChange(member.user_id, value)}
                  >
                    <SelectTrigger className="w-[140px]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {NON_LEADER_ROLES.map(([key, config]) => (
                        <SelectItem key={key} value={key}>
                          <div className="flex items-center gap-2">
                            <config.icon size={14} />
                            {config.name}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
                
                {/* Remove Member Button */}
                {isLeader && member.role !== 'leader' && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleRemoveMember(member.user_id, details?.full_name)}
                    className="text-slate-400 hover:text-red-600"
                    title="Remove member"
                  >
                    <X size={16} />
                  </Button>
                )}
              </div>
            </div>
          );
        })}
        
        {(!members || members.length === 0) && (
          <div className="p-8 text-center text-slate-500">
            {t('councilRooms.team.noMembers') || 'No members yet'}
          </div>
        )}
      </div>
    </div>
  );
};

export default MembersView;
