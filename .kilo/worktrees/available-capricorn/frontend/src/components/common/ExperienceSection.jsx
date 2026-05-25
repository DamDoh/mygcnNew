import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { profileAPI } from '../../lib/api';
import { SECTORS } from '../../lib/utils';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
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
  Briefcase,
  Plus,
  PencilSimple,
  Trash,
  Buildings,
  MapPin,
  Calendar,
  X,
  Check,
  FloppyDisk
} from '@phosphor-icons/react';

// Format date for display
const formatDateRange = (start, end, isCurrent) => {
  const startDate = start ? new Date(start + '-01').toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : '';
  if (isCurrent) return `${startDate} - Present`;
  const endDate = end ? new Date(end + '-01').toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : '';
  return `${startDate} - ${endDate}`;
};

// Calculate duration
const calculateDuration = (start, end, isCurrent) => {
  if (!start) return '';
  const startDate = new Date(start + '-01');
  const endDate = isCurrent || !end ? new Date() : new Date(end + '-01');
  const months = (endDate.getFullYear() - startDate.getFullYear()) * 12 + (endDate.getMonth() - startDate.getMonth());
  const years = Math.floor(months / 12);
  const remainingMonths = months % 12;
  if (years > 0 && remainingMonths > 0) return `${years} yr ${remainingMonths} mo`;
  if (years > 0) return `${years} yr`;
  return `${remainingMonths} mo`;
};

// Experience Form Dialog
const ExperienceFormDialog = ({ open, onClose, experience, userId, onSaved }) => {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    organization: '',
    location: '',
    start_date: '',
    end_date: '',
    is_current: false,
    description: '',
    sector: ''
  });

  useEffect(() => {
    if (experience) {
      setFormData({
        title: experience.title || '',
        organization: experience.organization || '',
        location: experience.location || '',
        start_date: experience.start_date || '',
        end_date: experience.end_date || '',
        is_current: experience.is_current || false,
        description: experience.description || '',
        sector: experience.sector || ''
      });
    } else {
      setFormData({
        title: '',
        organization: '',
        location: '',
        start_date: '',
        end_date: '',
        is_current: false,
        description: '',
        sector: ''
      });
    }
  }, [experience, open]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (experience) {
        await profileAPI.updateExperience(userId, experience.id, formData);
        toast.success(t('toast.experience_updated'));
      } else {
        await profileAPI.addExperience(userId, formData);
        toast.success(t('toast.experience_added'));
      }
      onSaved();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_experience'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Briefcase size={24} className="text-[var(--gcn-brand-primary)]" />
            {experience ? 'Edit Experience' : 'Add Experience'}
          </DialogTitle>
          <DialogDescription>
            Add your work history to showcase your professional journey
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div>
            <Label htmlFor="title">Title *</Label>
            <Input
              id="title"
              placeholder={t('experience.titlePlaceholder')}
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              required
              className="mt-1.5"
            />
          </div>

          <div>
            <Label htmlFor="organization">Organization *</Label>
            <div className="mt-1.5 relative">
              <Buildings size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                id="organization"
                placeholder={t('experience.companyPlaceholder')}
                className="pl-10"
                value={formData.organization}
                onChange={(e) => setFormData({ ...formData, organization: e.target.value })}
                required
              />
            </div>
          </div>

          <div>
            <Label htmlFor="location">Location</Label>
            <div className="mt-1.5 relative">
              <MapPin size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                id="location"
                placeholder={t('experience.locationPlaceholder')}
                className="pl-10"
                value={formData.location}
                onChange={(e) => setFormData({ ...formData, location: e.target.value })}
              />
            </div>
          </div>

          <div>
            <Label>{t('experience.sectorLabel')}</Label>
            <Select 
              value={formData.sector} 
              onValueChange={(v) => setFormData({ ...formData, sector: v })}
            >
              <SelectTrigger className="mt-1.5">
                <SelectValue placeholder={t('experience.selectSector')} />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(SECTORS).map(([key, info]) => (
                  <SelectItem key={key} value={key}>
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: info.color }} />
                      {t(`sectors.${key}.name`, { defaultValue: info.name })}
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="start_date">Start Date *</Label>
              <Input
                id="start_date"
                type="month"
                value={formData.start_date}
                onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                required
                className="mt-1.5"
              />
            </div>
            <div>
              <Label htmlFor="end_date">{t('experience.endDate')}</Label>
              <Input
                id="end_date"
                type="month"
                value={formData.end_date}
                onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                disabled={formData.is_current}
                className="mt-1.5"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.is_current}
              onChange={(e) => setFormData({ 
                ...formData, 
                is_current: e.target.checked,
                end_date: e.target.checked ? '' : formData.end_date
              })}
              className="w-4 h-4 rounded border-slate-300 text-[var(--gcn-brand-primary)]"
            />
            <span className="text-sm text-slate-700">I currently work here</span>
          </label>

          <div>
            <Label htmlFor="description">{t('experience.description')}</Label>
            <Textarea
              id="description"
              placeholder={t('experience.descPlaceholder')}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="mt-1.5 min-h-[100px]"
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              <X size={18} className="mr-2" />
              Cancel
            </Button>
            <Button type="submit" className="btn-gold" disabled={loading}>
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Saving...
                </span>
              ) : (
                <>
                  <FloppyDisk size={18} className="mr-2" />
                  Save
                </>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// Experience Card
const ExperienceCard = ({ experience, isOwner, onEdit, onDelete }) => {
  const sectorInfo = SECTORS[experience.sector] || {};

  return (
    <div className="group relative flex gap-4 pb-6 last:pb-0">
      {/* Timeline line */}
      <div className="absolute left-5 top-12 bottom-0 w-0.5 bg-slate-200 group-last:hidden" />
      
      {/* Icon */}
      <div 
        className="flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center text-white font-bold relative z-10"
        style={{ backgroundColor: sectorInfo.color || '#6B7280' }}
      >
        {experience.organization?.[0] || 'W'}
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between">
          <div>
            <h4 className="font-semibold text-slate-900">{experience.title}</h4>
            <p className="text-slate-700">{experience.organization}</p>
            <div className="flex items-center gap-3 mt-1 text-sm text-slate-500">
              <span>{formatDateRange(experience.start_date, experience.end_date, experience.is_current)}</span>
              <span className="text-slate-300">•</span>
              <span>{calculateDuration(experience.start_date, experience.end_date, experience.is_current)}</span>
            </div>
            {experience.location && (
              <p className="text-sm text-slate-500 flex items-center gap-1 mt-1">
                <MapPin size={14} />
                {experience.location}
              </p>
            )}
          </div>

          {isOwner && (
            <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                onClick={() => onEdit(experience)}
                className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg"
              >
                <PencilSimple size={18} />
              </button>
              <button
                onClick={() => onDelete(experience.id)}
                className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg"
              >
                <Trash size={18} />
              </button>
            </div>
          )}
        </div>

        {experience.description && (
          <p className="mt-2 text-slate-600 text-sm whitespace-pre-wrap">{experience.description}</p>
        )}
      </div>
    </div>
  );
};

// Main Experience Section Component
export const ExperienceSection = ({ userId, isOwner = false }) => {
  const { t } = useTranslation();
  const [experiences, setExperiences] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [editingExp, setEditingExp] = useState(null);

  const fetchExperiences = async () => {
    try {
      const response = await profileAPI.getExperiences(userId);
      setExperiences(response.data.experiences || []);
    } catch (error) {
      console.error('Failed to fetch experiences:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (userId) {
      fetchExperiences();
    }
  }, [userId]);

  const handleEdit = (exp) => {
    setEditingExp(exp);
    setShowDialog(true);
  };

  const handleDelete = async (expId) => {
    if (!confirm('Are you sure you want to delete this experience?')) return;
    
    try {
      await profileAPI.deleteExperience(userId, expId);
      toast.success(t('toast.experience_deleted'));
      fetchExperiences();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_experience'));
    }
  };

  const handleAdd = () => {
    setEditingExp(null);
    setShowDialog(true);
  };

  if (loading) {
    return (
      <div className="gcn-card p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-slate-200 rounded w-1/4" />
          <div className="h-20 bg-slate-200 rounded" />
        </div>
      </div>
    );
  }

  return (
    <div className="gcn-card p-6">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
          <Briefcase size={22} className="text-[var(--gcn-brand-primary)]" />
          Experience
        </h3>
        {isOwner && (
          <Button variant="outline" size="sm" onClick={handleAdd}>
            <Plus size={16} className="mr-1" />
            Add
          </Button>
        )}
      </div>

      {experiences.length === 0 ? (
        <div className="text-center py-8 text-slate-500">
          <Briefcase size={32} className="mx-auto mb-2 opacity-50" />
          <p>{t('experience.noExperience')}</p>
          {isOwner && (
            <Button variant="link" onClick={handleAdd} className="mt-2">
              Add your first experience
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {experiences.map((exp) => (
            <ExperienceCard
              key={exp.id}
              experience={exp}
              isOwner={isOwner}
              onEdit={handleEdit}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      <ExperienceFormDialog
        open={showDialog}
        onClose={() => setShowDialog(false)}
        experience={editingExp}
        userId={userId}
        onSaved={fetchExperiences}
      />
    </div>
  );
};

export default ExperienceSection;
