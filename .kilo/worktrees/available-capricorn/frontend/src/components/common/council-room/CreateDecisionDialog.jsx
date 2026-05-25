import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Textarea } from '../../ui/textarea';
import { Label } from '../../ui/label';
import { toast } from 'sonner';
import api from '../../../lib/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../../ui/dialog';

/**
 * CreateDecisionDialog - Modal for creating new decisions
 */
export const CreateDecisionDialog = ({ open, onOpenChange, roomId, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    decision_type: 'approval',
    options: [t('councilRooms.decisionItems.approve'), t('councilRooms.decisionItems.reject'), t('councilRooms.decisionItems.abstain')]
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title.trim()) return;

    setLoading(true);
    try {
      await api.post(`/council-rooms/${roomId}/decisions`, formData);

      toast.success(t('councilRooms.decisionItems.decisionCreated'));
      onOpenChange(false);
      onSuccess();
      setFormData({ title: '', description: '', decision_type: 'approval', options: [t('councilRooms.decisionItems.approve'), t('councilRooms.decisionItems.reject'), t('councilRooms.decisionItems.abstain')] });
    } catch (error) {
      toast.error(t('councilRooms.decisionItems.failedToCreateDecision'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('councilRooms.decisionItems.createDecision')}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Label>{t('councilRooms.decisionItems.decisionTitle')} *</Label>
            <Input
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder={t('councilRooms.decisionItems.decisionTitlePlaceholder')}
              required
            />
          </div>
          <div>
            <Label>{t('councilRooms.decisionItems.description')}</Label>
            <Textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder={t('councilRooms.decisionItems.descriptionPlaceholder')}
              rows={3}
            />
          </div>
          <Button type="submit" className="w-full btn-primary" disabled={loading}>
            {loading ? t('councilRooms.decisionItems.creating') : t('councilRooms.decisionItems.createDecision')}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default CreateDecisionDialog;
