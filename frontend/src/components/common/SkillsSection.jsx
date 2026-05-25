import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { profileAPI } from '../../lib/api';
import { UserAvatar } from './UserAvatar';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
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
  Sparkle,
  Plus,
  Trash,
  ThumbsUp,
  ShieldCheck,
  Users,
  X,
  Check,
  Star
} from '@phosphor-icons/react';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const SKILL_CATEGORIES = [
  { value: 'leadership', label: 'Leadership' },
  { value: 'policy', label: 'Policy & Governance' },
  { value: 'technical', label: 'Technical' },
  { value: 'communication', label: 'Communication' },
  { value: 'strategy', label: 'Strategy' },
  { value: 'innovation', label: 'Innovation' },
  { value: 'sustainability', label: 'Sustainability' },
  { value: 'finance', label: 'Finance' },
  { value: 'operations', label: 'Operations' },
  { value: 'other', label: 'Other' }
];

// Skill Card with Endorsement
const SkillCard = ({ skill, isOwner, currentUserId, onEndorse, onRemoveEndorsement, onDelete, onVerify, canVerify }) => {
  const hasEndorsed = skill.endorsed_by?.includes(currentUserId);
  const isVerified = skill.is_verified;

  return (
    <div className={`group relative p-4 rounded-xl border transition-all ${
      isVerified 
        ? 'border-emerald-200 bg-emerald-50/50' 
        : 'border-slate-200 bg-white hover:border-slate-300'
    }`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-slate-900">{skill.name}</h4>
            {isVerified && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs font-medium rounded-full">
                <ShieldCheck size={12} weight="fill" />
                Verified
              </span>
            )}
          </div>
          
          {skill.category && (
            <p className="text-xs text-slate-500 mt-0.5 capitalize">{skill.category}</p>
          )}

          {/* Endorsement count and avatars */}
          <div className="flex items-center gap-2 mt-3">
            <div className="flex items-center gap-1 text-sm text-slate-600">
              <ThumbsUp size={16} className="text-blue-500" />
              <span className="font-medium">{skill.endorsement_count || 0}</span>
              <span className="text-slate-400">endorsements</span>
            </div>
            
            {skill.top_endorsers?.length > 0 && (
              <div className="flex -space-x-2">
                {skill.top_endorsers.slice(0, 3).map((endorser) => (
                  <div key={endorser.id} className="w-6 h-6 rounded-full border-2 border-white overflow-hidden">
                    {endorser.avatar_storage_path ? (
                      <img 
                        src={`${API_URL}/api/profiles/${endorser.id}/avatar`}
                        alt={endorser.full_name}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <UserAvatar user={endorser} size="xs" />
                    )}
                  </div>
                ))}
                {skill.endorsement_count > 3 && (
                  <div className="w-6 h-6 rounded-full border-2 border-white bg-slate-100 flex items-center justify-center text-xs text-slate-500">
                    +{skill.endorsement_count - 3}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          {!isOwner && currentUserId && (
            <button
              onClick={() => hasEndorsed ? onRemoveEndorsement(skill.id) : onEndorse(skill.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                hasEndorsed
                  ? 'bg-blue-100 text-blue-700 hover:bg-blue-200'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              <ThumbsUp size={16} weight={hasEndorsed ? 'fill' : 'regular'} />
              {hasEndorsed ? 'Endorsed' : 'Endorse'}
            </button>
          )}
          
          {!isVerified && canVerify && !isOwner && (
            <button
              onClick={() => onVerify(skill.id)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium bg-emerald-100 text-emerald-700 hover:bg-emerald-200 transition-colors"
              title={t('skills.verifySkill')}
            >
              <ShieldCheck size={16} />
              Verify
            </button>
          )}

          {isOwner && (
            <button
              onClick={() => onDelete(skill.id)}
              className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg opacity-0 group-hover:opacity-100 transition-all"
            >
              <Trash size={18} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// Add Skill Dialog
const AddSkillDialog = ({ open, onClose, userId, onSaved }) => {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    category: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      toast.error(t('toast.please_enter_a_skill_name'));
      return;
    }

    setLoading(true);
    try {
      await profileAPI.addSkill(userId, formData);
      toast.success(t('toast.skill_added'));
      setFormData({ name: '', category: '' });
      onSaved();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_add_skill'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Sparkle size={24} className="text-purple-500" />
            Add Skill
          </DialogTitle>
          <DialogDescription>
            Add a skill to your profile. Others can endorse your skills to build credibility.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div>
            <label className="text-sm font-medium text-slate-700">Skill Name *</label>
            <Input
              placeholder={t('skills.addPlaceholder')}
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
              className="mt-1.5"
            />
          </div>

          <div>
            <label className="text-sm font-medium text-slate-700">Category</label>
            <Select 
              value={formData.category} 
              onValueChange={(v) => setFormData({ ...formData, category: v })}
            >
              <SelectTrigger className="mt-1.5">
                <SelectValue placeholder={t('common.selectCategory')} />
              </SelectTrigger>
              <SelectContent>
                {SKILL_CATEGORIES.map(cat => (
                  <SelectItem key={cat.value} value={cat.value}>
                    {cat.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              <X size={18} className="mr-2" />
              Cancel
            </Button>
            <Button type="submit" className="btn-gold" disabled={loading}>
              {loading ? 'Adding...' : 'Add Skill'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// Main Skills Section Component
export const SkillsSection = ({ userId, isOwner = false }) => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);

  // Check if current user can verify skills (admin or high trust score)
  const canVerify = user?.is_admin || (user?.trust_score && user.trust_score >= 500);

  const fetchSkills = async () => {
    try {
      const response = await profileAPI.getSkills(userId);
      setSkills(response.data.skills || []);
    } catch (error) {
      console.error('Failed to fetch skills:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (userId) {
      fetchSkills();
    }
  }, [userId]);

  const handleEndorse = async (skillId) => {
    try {
      await profileAPI.endorseSkill(userId, skillId);
      toast.success(t('toast.skill_endorsed'));
      fetchSkills();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_endorse_skill'));
    }
  };

  const handleRemoveEndorsement = async (skillId) => {
    try {
      await profileAPI.removeEndorsement(userId, skillId);
      toast.success(t('toast.endorsement_removed'));
      fetchSkills();
    } catch (error) {
      toast.error(t('toast.failed_to_remove_endorsement'));
    }
  };

  const handleDelete = async (skillId) => {
    if (!confirm('Are you sure you want to delete this skill?')) return;
    
    try {
      await profileAPI.deleteSkill(userId, skillId);
      toast.success(t('toast.skill_deleted'));
      fetchSkills();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_skill'));
    }
  };

  const handleVerify = async (skillId) => {
    try {
      await profileAPI.verifySkill(userId, skillId);
      toast.success(t('toast.skill_verified'));
      fetchSkills();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_verify_skill'));
    }
  };

  // Group skills by verification status
  const verifiedSkills = skills.filter(s => s.is_verified);
  const unverifiedSkills = skills.filter(s => !s.is_verified);

  if (loading) {
    return (
      <div className="gcn-card p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-slate-200 rounded w-1/4" />
          <div className="grid grid-cols-2 gap-4">
            <div className="h-20 bg-slate-200 rounded" />
            <div className="h-20 bg-slate-200 rounded" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="gcn-card p-6">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
          <Sparkle size={22} className="text-purple-500" />
          Skills & Expertise
        </h3>
        {isOwner && (
          <Button variant="outline" size="sm" onClick={() => setShowDialog(true)}>
            <Plus size={16} className="mr-1" />
            Add Skill
          </Button>
        )}
      </div>

      {skills.length === 0 ? (
        <div className="text-center py-8 text-slate-500">
          <Sparkle size={32} className="mx-auto mb-2 opacity-50" />
          <p>{t('skills.noSkills')}</p>
          {isOwner && (
            <Button variant="link" onClick={() => setShowDialog(true)} className="mt-2">
              Add your first skill
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {/* Verified Skills */}
          {verifiedSkills.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-emerald-700 mb-3 flex items-center gap-1">
                <ShieldCheck size={16} />
                Verified Skills ({verifiedSkills.length})
              </h4>
              <div className="grid gap-3">
                {verifiedSkills.map((skill) => (
                  <SkillCard
                    key={skill.id}
                    skill={skill}
                    isOwner={isOwner}
                    currentUserId={user?.id}
                    onEndorse={handleEndorse}
                    onRemoveEndorsement={handleRemoveEndorsement}
                    onDelete={handleDelete}
                    onVerify={handleVerify}
                    canVerify={canVerify}
                  />
                ))}
              </div>
            </div>
          )}

          {/* Unverified Skills */}
          {unverifiedSkills.length > 0 && (
            <div>
              {verifiedSkills.length > 0 && (
                <h4 className="text-sm font-medium text-slate-500 mb-3">
                  Other Skills ({unverifiedSkills.length})
                </h4>
              )}
              <div className="grid gap-3">
                {unverifiedSkills.map((skill) => (
                  <SkillCard
                    key={skill.id}
                    skill={skill}
                    isOwner={isOwner}
                    currentUserId={user?.id}
                    onEndorse={handleEndorse}
                    onRemoveEndorsement={handleRemoveEndorsement}
                    onDelete={handleDelete}
                    onVerify={handleVerify}
                    canVerify={canVerify}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {!isOwner && user && skills.length > 0 && (
        <p className="text-xs text-slate-400 mt-4 text-center">
          Endorse skills you've seen demonstrated to help build trust
        </p>
      )}

      <AddSkillDialog
        open={showDialog}
        onClose={() => setShowDialog(false)}
        userId={userId}
        onSaved={fetchSkills}
      />
    </div>
  );
};

export default SkillsSection;
