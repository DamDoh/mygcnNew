import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import api from '../../../lib/api';
import { UserAvatar } from '../UserAvatar';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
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
  UsersThree,
  Plus,
  Trash,
  Crown,
  UserPlus,
  UserMinus,
  Gear,
  LinkBreak
} from '@phosphor-icons/react';

const SubgroupManager = ({ roomId, roomMembers, canManage }) => {
  const { t } = useTranslation();
  const [subgroups, setSubgroups] = useState([]);
  const [selectedSubgroup, setSelectedSubgroup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [memberDialogOpen, setMemberDialogOpen] = useState(false);
  const [inviteDialogOpen, setInviteDialogOpen] = useState(false);
  
  // Forms
  const [newSubgroup, setNewSubgroup] = useState({
    name: '',
    description: '',
    lead: ''
  });
  
  const [inviteData, setInviteData] = useState({
    expires_in_hours: 72
  });
  
  useEffect(() => {
    fetchSubgroups();
  }, [roomId]);
  
  const fetchSubgroups = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/subgroups`);
      setSubgroups(response.data.subgroups || []);
    } catch (error) {
      console.error('Failed to fetch subgroups:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const fetchSubgroupDetails = async (subgroupId) => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/subgroups/${subgroupId}`);
      setSelectedSubgroup(response.data);
    } catch (error) {
      console.error('Failed to fetch subgroup:', error);
      toast.error(t('toast.failed_to_load_subgroup_details'));
    }
  };
  
  const handleCreateSubgroup = async () => {
    if (!newSubgroup.name.trim()) {
      toast.error(t('toast.please_enter_a_subgroup_name'));
      return;
    }
    
    try {
      const response = await api.post(`/council-rooms/${roomId}/subgroups`, newSubgroup);
      setSubgroups([...subgroups, response.data]);
      setCreateDialogOpen(false);
      setNewSubgroup({ name: '', description: '', lead: '' });
      toast.success(t('toast.subgroup_created'));
    } catch (error) {
      toast.error(t('toast.failed_to_create_subgroup'));
    }
  };
  
  const handleDeleteSubgroup = async (subgroupId) => {
    if (!confirm('Are you sure you want to delete this subgroup?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/subgroups/${subgroupId}`);
      setSubgroups(subgroups.filter(s => s.id !== subgroupId));
      if (selectedSubgroup?.id === subgroupId) {
        setSelectedSubgroup(null);
      }
      toast.success(t('toast.subgroup_deleted'));
    } catch (error) {
      toast.error(t('toast.failed_to_delete_subgroup'));
    }
  };
  
  const handleAddMember = async (userId) => {
    try {
      await api.post(`/council-rooms/${roomId}/subgroups/${selectedSubgroup.id}/members`, {
        user_id: userId
      });
      fetchSubgroupDetails(selectedSubgroup.id);
      setMemberDialogOpen(false);
      toast.success(t('toast.member_added'));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_add_member'));
    }
  };
  
  const handleRemoveMember = async (userId) => {
    if (!confirm('Remove this member from the subgroup?')) return;
    
    try {
      await api.delete(`/council-rooms/${roomId}/subgroups/${selectedSubgroup.id}/members/${userId}`);
      fetchSubgroupDetails(selectedSubgroup.id);
      toast.success(t('toast.member_removed'));
    } catch (error) {
      toast.error(t('toast.failed_to_remove_member'));
    }
  };
  
  const handleGenerateInvite = async () => {
    try {
      const response = await api.post(
        `/council-rooms/${roomId}/subgroups/${selectedSubgroup.id}/invite`,
        inviteData
      );
      setInviteDialogOpen(false);
      // Show the invite code (in production, would show in modal)
      toast.success(`Invite code: ${response.data.invite_code}`);
      // Copy to clipboard
      navigator.clipboard.writeText(response.data.join_url);
      toast.info(t('toast.invite_link_copied_to_clipboard'));
    } catch (error) {
      toast.error(t('toast.failed_to_generate_invite'));
    }
  };
  
  const handleUpdateSubgroup = async (field, value) => {
    try {
      await api.patch(`/council-rooms/${roomId}/subgroups/${selectedSubgroup.id}`, {
        [field]: value
      });
      fetchSubgroups();
      toast.success(t('toast.subgroup_updated'));
    } catch (error) {
      toast.error(t('toast.failed_to_update_subgroup'));
    }
  };
  
  // Get available members (those not already in this subgroup)
  const availableMembers = roomMembers?.filter(
    m => !selectedSubgroup?.members?.includes(m.user_id)
  ) || [];
  
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }
  
  return (
    <div className="space-y-6">
      {/* Subgroup List */}
      {!selectedSubgroup ? (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
              <UsersThree size={20} className="text-purple-500" />
              {t('councilRooms.subgroups.title')}
            </h2>
            {canManage && (
              <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
                <DialogTrigger asChild>
                  <Button size="sm" className="btn-primary">
                    <Plus size={16} className="mr-1" />
                    {t('councilRooms.subgroups.createSubgroup')}
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>{t('councilRooms.subgroup.createSubgroup')}</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4">
                    <div>
                      <Label>Name *</Label>
                      <Input
                        value={newSubgroup.name}
                        onChange={(e) => setNewSubgroup({ ...newSubgroup, name: e.target.value })}
                        placeholder={t('councilRooms.subgroups.namePlaceholder')}
                      />
                    </div>
                    <div>
                      <Label>{t('common.description')}</Label>
                      <Textarea
                        value={newSubgroup.description}
                        onChange={(e) => setNewSubgroup({ ...newSubgroup, description: e.target.value })}
                        placeholder="What is this subgroup focused on?"
                        rows={3}
                      />
                    </div>
                    <div>
                      <Label>Lead (optional)</Label>
                      <Select
                        value={newSubgroup.lead}
                        onValueChange={(value) => setNewSubgroup({ ...newSubgroup, lead: value })}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select a lead" />
                        </SelectTrigger>
                        <SelectContent>
                          {roomMembers?.map((member) => (
                            <SelectItem key={member.user_id} value={member.user_id}>
                              {member.user_id}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <Button onClick={handleCreateSubgroup} className="btn-primary w-full">
                      Create Subgroup
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>
            )}
          </div>
          
          {subgroups.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <UsersThree size={48} className="mx-auto mb-2 opacity-50" />
              <p>{t('councilRooms.subgroups.noSubgroups')}</p>
              {canManage && <p className="text-sm">{t('councilRooms.subgroups.noSubgroupsDesc')}</p>}
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {subgroups.map((subgroup) => (
                <div
                  key={subgroup.id}
                  className="bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => fetchSubgroupDetails(subgroup.id)}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-medium text-slate-900">{subgroup.name}</h3>
                      <p className="text-sm text-slate-500 mt-1 line-clamp-2">
                        {subgroup.description || 'No description'}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 mt-4 text-sm text-slate-500">
                    <span className="flex items-center gap-1">
                      <UsersThree size={14} />
                      {subgroup.member_count || 0} members
                    </span>
                  </div>
                  {subgroup.lead_details && (
                    <div className="flex items-center gap-2 mt-3 pt-3 border-t border-slate-100">
                      <Crown size={14} className="text-amber-500" />
                      <span className="text-sm text-slate-600">Lead: {subgroup.lead_details.full_name}</span>
                    </div>
                  )}
                  {canManage && (
                    <div className="flex gap-2 mt-3 pt-3 border-t border-slate-100">
                      <Button
                        size="sm"
                        variant="ghost"
                        className="text-red-500"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteSubgroup(subgroup.id);
                        }}
                      >
                        <Trash size={14} />
                      </Button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        /* Subgroup Detail */
        <div>
          <div className="flex items-center justify-between mb-4">
            <button
              onClick={() => setSelectedSubgroup(null)}
              className="text-sm text-slate-600 hover:text-[var(--gcn-brand-primary)]"
            >
              ← Back to subgroups
            </button>
            {canManage && (
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setInviteDialogOpen(true)}
                >
                  <LinkBreak size={16} className="mr-1" />
                  Generate Invite
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setMemberDialogOpen(true)}
                >
                  <UserPlus size={16} className="mr-1" />
                  Add Members
                </Button>
              </div>
            )}
          </div>
          
          {/* Subgroup Header */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 mb-4">
            <h2 className="text-xl font-semibold text-slate-900">{selectedSubgroup.name}</h2>
            {selectedSubgroup.description && (
              <p className="text-slate-600 mt-1">{selectedSubgroup.description}</p>
            )}
            
            <div className="flex items-center gap-4 mt-4 pt-4 border-t border-slate-100">
              <div className="flex items-center gap-2">
                <UsersThree size={16} className="text-slate-400" />
                <span className="text-sm text-slate-600">
                  {selectedSubgroup.member_count || 0} members
                </span>
              </div>
              {selectedSubgroup.lead_details && (
                <div className="flex items-center gap-2">
                  <Crown size={16} className="text-amber-500" />
                  <span className="text-sm text-slate-600">
                    Lead: {selectedSubgroup.lead_details.full_name}
                  </span>
                </div>
              )}
              <span className="text-sm text-slate-500">
                Created {selectedSubgroup.created_at?.split('T')[0]}
              </span>
            </div>
          </div>
          
          {/* Members List */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-4">{t('common.members')}</h3>
            {selectedSubgroup.member_details?.length > 0 ? (
              <div className="space-y-3">
                {selectedSubgroup.member_details.map((member) => (
                  <div
                    key={member.user_id}
                    className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-full bg-slate-200 overflow-hidden">
                        {member.avatar_url ? (
                          <img src={member.avatar_url} alt="" className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-slate-500">
                            {member.full_name?.charAt(0)}
                          </div>
                        )}
                      </div>
                      <div>
                        <p className="font-medium text-slate-900">{member.full_name}</p>
                        {selectedSubgroup.lead === member.user_id && (
                          <span className="text-xs text-amber-600 flex items-center gap-1">
                            <Crown size={12} /> Lead
                          </span>
                        )}
                      </div>
                    </div>
                    {canManage && selectedSubgroup.lead !== member.user_id && (
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-red-500"
                        onClick={() => handleRemoveMember(member.user_id)}
                      >
                        <UserMinus size={16} />
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-slate-400 text-center py-4">No members in this subgroup</p>
            )}
          </div>
          
          {/* Invite Dialog */}
          <Dialog open={inviteDialogOpen} onOpenChange={setInviteDialogOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Generate Invite Link</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label>Expires in (hours)</Label>
                  <Select
                    value={inviteData.expires_in_hours.toString()}
                    onValueChange={(value) => setInviteData({ ...inviteData, expires_in_hours: parseInt(value) })}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="24">24 hours</SelectItem>
                      <SelectItem value="72">72 hours (3 days)</SelectItem>
                      <SelectItem value="168">168 hours (1 week)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <Button onClick={handleGenerateInvite} className="btn-primary w-full">
                  Generate Invite
                </Button>
              </div>
            </DialogContent>
          </Dialog>
          
          {/* Add Member Dialog */}
          <Dialog open={memberDialogOpen} onOpenChange={setMemberDialogOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Add Members</DialogTitle>
              </DialogHeader>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {availableMembers.length === 0 ? (
                  <p className="text-slate-400 text-center py-4">All room members are already in this subgroup</p>
                ) : (
                  availableMembers.map((member) => (
                    <button
                      key={member.user_id}
                      onClick={() => handleAddMember(member.user_id)}
                      className="w-full flex items-center gap-3 p-3 bg-slate-50 rounded-lg hover:bg-slate-100 text-left"
                    >
                      <div className="w-8 h-8 rounded-full bg-slate-200 overflow-hidden">
                        {/* Would show avatar here */}
                      </div>
                      <span className="text-slate-900">{member.user_id}</span>
                    </button>
                  ))
                )}
              </div>
            </DialogContent>
          </Dialog>
        </div>
      )}
    </div>
  );
};

export default SubgroupManager;