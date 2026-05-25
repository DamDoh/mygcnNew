import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { profileAPI } from '../../lib/api';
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
import { toast } from 'sonner';
import {
  GraduationCap,
  Plus,
  Trash,
  Buildings,
  Calendar,
  FloppyDisk
} from '@phosphor-icons/react';

// Education Form Dialog
const EducationFormDialog = ({ open, onClose, userId, onSaved }) => {
  const [loading, setLoading] = useState(false);
  const currentYear = new Date().getFullYear();
  const [formData, setFormData] = useState({
    institution: '',
    degree: '',
    field_of_study: '',
    start_year: '',
    end_year: '',
    description: ''
  });

  useEffect(() => {
    if (open) {
      setFormData({
        institution: '',
        degree: '',
        field_of_study: '',
        start_year: '',
        end_year: '',
        description: ''
      });
    }
  }, [open]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.institution || !formData.degree || !formData.start_year) {
      toast.error(t('toast.please_fill_in_required_fields'));
      return;
    }

    setLoading(true);
    try {
      const payload = {
        ...formData,
        start_year: parseInt(formData.start_year),
        end_year: formData.end_year ? parseInt(formData.end_year) : null
      };
      await profileAPI.addEducation(userId, payload);
      toast.success(t('toast.education_added'));
      onSaved();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_education'));
    } finally {
      setLoading(false);
    }
  };

  // Generate year options
  const years = [];
  for (let year = currentYear + 5; year >= 1950; year--) {
    years.push(year);
  }

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <GraduationCap size={24} className="text-blue-600" />
            Add Education
          </DialogTitle>
          <DialogDescription>
            Add your educational background to showcase your qualifications
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div>
            <Label htmlFor="institution">{t('education.institution')} *</Label>
            <div className="mt-1.5 relative">
              <Buildings size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                id="institution"
                placeholder={t('education.institutionPlaceholder')}
                className="pl-10"
                value={formData.institution}
                onChange={(e) => setFormData({ ...formData, institution: e.target.value })}
                required
              />
            </div>
          </div>

          <div>
            <Label htmlFor="degree">{t('education.degree')} *</Label>
            <Input
              id="degree"
              placeholder={t('education.degreePlaceholder')}
              value={formData.degree}
              onChange={(e) => setFormData({ ...formData, degree: e.target.value })}
              required
              className="mt-1.5"
            />
          </div>

          <div>
            <Label htmlFor="field_of_study">{t('education.fieldOfStudy')}</Label>
            <Input
              id="field_of_study"
              placeholder={t('education.fieldPlaceholder')}
              value={formData.field_of_study}
              onChange={(e) => setFormData({ ...formData, field_of_study: e.target.value })}
              className="mt-1.5"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="start_year">{t('education.startYear')} *</Label>
              <select
                id="start_year"
                value={formData.start_year}
                onChange={(e) => setFormData({ ...formData, start_year: e.target.value })}
                required
                className="mt-1.5 w-full px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--gcn-brand-primary)] focus:border-transparent"
              >
                <option value="">{t('education.selectYear')}</option>
                {years.map(year => (
                  <option key={year} value={year}>{year}</option>
                ))}
              </select>
            </div>
            <div>
              <Label htmlFor="end_year">{t('education.endYear')}</Label>
              <select
                id="end_year"
                value={formData.end_year}
                onChange={(e) => setFormData({ ...formData, end_year: e.target.value })}
                className="mt-1.5 w-full px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--gcn-brand-primary)] focus:border-transparent"
              >
                <option value="">{t('education.selectYear')}</option>
                {years.map(year => (
                  <option key={year} value={year}>{year}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <Label htmlFor="description">{t('education.descActivities')}</Label>
            <Textarea
              id="description"
              placeholder={t('education.descPlaceholder')}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="mt-1.5 min-h-[80px]"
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

// Education Card
const EducationCard = ({ education, isOwner, onDelete }) => {
  const formatYears = () => {
    if (education.end_year) {
      return `${education.start_year} - ${education.end_year}`;
    }
    return `${education.start_year} - Present`;
  };

  return (
    <div className="group relative flex gap-4 pb-6 last:pb-0">
      {/* Timeline line */}
      <div className="absolute left-5 top-12 bottom-0 w-0.5 bg-slate-200 group-last:hidden" />
      
      {/* Icon */}
      <div className="flex-shrink-0 w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center text-white font-bold relative z-10">
        <GraduationCap size={20} weight="fill" />
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between">
          <div>
            <h4 className="font-semibold text-slate-900">{education.institution}</h4>
            <p className="text-slate-700">{education.degree}</p>
            {education.field_of_study && (
              <p className="text-sm text-slate-600">{education.field_of_study}</p>
            )}
            <div className="flex items-center gap-1 mt-1 text-sm text-slate-500">
              <Calendar size={14} />
              <span>{formatYears()}</span>
            </div>
          </div>

          {isOwner && (
            <button
              onClick={() => onDelete(education.id)}
              className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg opacity-0 group-hover:opacity-100 transition-all"
            >
              <Trash size={18} />
            </button>
          )}
        </div>

        {education.description && (
          <p className="mt-2 text-slate-600 text-sm whitespace-pre-wrap">{education.description}</p>
        )}
      </div>
    </div>
  );
};

// Main Education Section Component
export const EducationSection = ({ userId, isOwner = false }) => {
  const { t } = useTranslation();
  const [education, setEducation] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);

  const fetchEducation = async () => {
    try {
      const response = await profileAPI.getEducation(userId);
      setEducation(response.data.education || []);
    } catch (error) {
      console.error('Failed to fetch education:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (userId) {
      fetchEducation();
    }
  }, [userId]);

  const handleDelete = async (eduId) => {
    if (!confirm('Are you sure you want to delete this education entry?')) return;
    
    try {
      await profileAPI.deleteEducation(userId, eduId);
      toast.success(t('toast.education_deleted'));
      fetchEducation();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_education'));
    }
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
          <GraduationCap size={22} className="text-blue-600" />
          Education
        </h3>
        {isOwner && (
          <Button variant="outline" size="sm" onClick={() => setShowDialog(true)}>
            <Plus size={16} className="mr-1" />
            Add
          </Button>
        )}
      </div>

      {education.length === 0 ? (
        <div className="text-center py-8 text-slate-500">
          <GraduationCap size={32} className="mx-auto mb-2 opacity-50" />
          <p>{t('education.noEducation')}</p>
          {isOwner && (
            <Button variant="link" onClick={() => setShowDialog(true)} className="mt-2">
              Add your education
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {education.map((edu) => (
            <EducationCard
              key={edu.id}
              education={edu}
              isOwner={isOwner}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      <EducationFormDialog
        open={showDialog}
        onClose={() => setShowDialog(false)}
        userId={userId}
        onSaved={fetchEducation}
      />
    </div>
  );
};

export default EducationSection;
