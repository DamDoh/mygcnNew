import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import api from '../../lib/api';
import {
  EnvelopeSimple,
  Calendar,
  ChartBar,
  Bell,
  BellSlash,
  CheckCircle,
  Eye,
  PaperPlaneTilt,
  Clock,
  CalendarBlank,
  Gear,
  ToggleLeft as Toggle
} from '@phosphor-icons/react';

/**
 * DigestPreferences - User preferences for weekly digest emails
 */
export const DigestPreferences = () => {
  const { t } = useTranslation();
  const [preferences, setPreferences] = useState({
    council_rooms_disabled: false,
    frequency: 'weekly'
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchPreferences();
  }, []);

  const fetchPreferences = async () => {
    try {
      const response = await api.get('/users/me/digest-preferences');
      setPreferences(response.data.preferences || {
        council_rooms_disabled: false,
        frequency: 'weekly'
      });
    } catch (error) {
      console.error('Failed to fetch preferences:', error);
    } finally {
      setLoading(false);
    }
  };

  const updatePreferences = async (updates) => {
    setSaving(true);
    try {
      await api.patch('/users/me/digest-preferences', updates);
      setPreferences(prev => ({ ...prev, ...updates }));
      toast.success(t('toast.preferences_updated'));
    } catch (error) {
      toast.error(t('toast.failed_to_update_preferences'));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 text-center">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
      </div>
    );
  }

  const frequencyOptions = [
    { value: 'daily', label: 'Daily', desc: 'Every day at 9:00 AM UTC' },
    { value: 'weekly', label: 'Weekly', desc: 'Every Monday at 9:00 AM UTC' },
    { value: 'monthly', label: 'Monthly', desc: '1st of each month at 9:00 AM UTC' }
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
          <EnvelopeSimple size={20} className="text-blue-600" />
        </div>
        <div>
          <h3 className="font-semibold text-slate-900">{t('digest.emailSettings')}</h3>
          <p className="text-sm text-slate-500">Get activity summaries from your Council Rooms</p>
        </div>
      </div>

      {/* Master Toggle */}
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            {preferences.council_rooms_disabled ? (
              <BellSlash size={20} className="text-slate-400" />
            ) : (
              <Bell size={20} className="text-green-600" />
            )}
            <div>
              <p className="font-medium text-slate-800">Council Room Digests</p>
              <p className="text-sm text-slate-500">
                {preferences.council_rooms_disabled 
                  ? 'Disabled - you won\'t receive digest emails'
                  : 'Enabled - you\'ll receive activity summaries'
                }
              </p>
            </div>
          </div>
          
          <Button
            variant={preferences.council_rooms_disabled ? 'outline' : 'default'}
            size="sm"
            onClick={() => updatePreferences({ 
              council_rooms_disabled: !preferences.council_rooms_disabled 
            })}
            disabled={saving}
            className={!preferences.council_rooms_disabled ? 'bg-green-600 hover:bg-green-700' : ''}
            data-testid="digest-toggle-btn"
          >
            {preferences.council_rooms_disabled ? 'Enable' : 'Enabled'}
          </Button>
        </div>
      </div>

      {/* Frequency Selection */}
      {!preferences.council_rooms_disabled && (
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <div className="flex items-center gap-2 mb-4">
            <Clock size={18} className="text-slate-500" />
            <h4 className="font-medium text-slate-800">Digest Frequency</h4>
          </div>
          
          <div className="grid grid-cols-3 gap-3">
            {frequencyOptions.map((opt) => (
              <button
                key={opt.value}
                onClick={() => updatePreferences({ frequency: opt.value })}
                disabled={saving}
                className={`p-4 rounded-lg border-2 text-left transition-all ${
                  preferences.frequency === opt.value
                    ? 'border-blue-500 bg-blue-50'
                    : 'border-slate-200 hover:border-slate-300'
                }`}
                data-testid={`frequency-${opt.value}`}
              >
                <p className={`font-medium ${
                  preferences.frequency === opt.value ? 'text-blue-700' : 'text-slate-700'
                }`}>
                  {opt.label}
                </p>
                <p className="text-xs text-slate-500 mt-1">{opt.desc}</p>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* What's included */}
      {!preferences.council_rooms_disabled && (
        <div className="bg-slate-50 rounded-lg p-4">
          <h4 className="font-medium text-slate-700 mb-3">What's included in your digest:</h4>
          <ul className="space-y-2">
            <li className="flex items-center gap-2 text-sm text-slate-600">
              <CheckCircle size={16} className="text-green-500" />
              Messages and activity summary
            </li>
            <li className="flex items-center gap-2 text-sm text-slate-600">
              <CheckCircle size={16} className="text-green-500" />
              {t('digest.tasksCompleted')}
            </li>
            <li className="flex items-center gap-2 text-sm text-slate-600">
              <CheckCircle size={16} className="text-green-500" />
              {t('digest.upcomingMeetings')}
            </li>
            <li className="flex items-center gap-2 text-sm text-slate-600">
              <CheckCircle size={16} className="text-green-500" />
              {t('digest.topContributors')}
            </li>
            <li className="flex items-center gap-2 text-sm text-slate-600">
              <CheckCircle size={16} className="text-green-500" />
              {t('digest.overdueTasks')}
            </li>
          </ul>
          <p className="text-xs text-slate-400 mt-3">
            💡 Leaders can customize digest sections in each Council Room's settings
          </p>
        </div>
      )}
    </div>
  );
};

/**
 * DigestPreview - Preview the weekly digest for a specific room
 */
export const DigestPreview = ({ roomId, onSendNow }) => {
  const [digest, setDigest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    fetchDigest();
  }, [roomId]);

  const fetchDigest = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/digest/preview`);
      setDigest(response.data.digest);
    } catch (error) {
      console.error('Failed to fetch digest:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSendNow = async () => {
    setSending(true);
    try {
      await api.post(`/council-rooms/${roomId}/digest/send-now`);
      toast.success(t('toast.digest_sent_to_all_members'));
      onSendNow?.();
    } catch (error) {
      toast.error(t('toast.failed_to_send_digest'));
    } finally {
      setSending(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 text-center">
        <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
      </div>
    );
  }

  if (!digest) {
    return (
      <div className="p-6 text-center text-slate-500">
        <ChartBar size={48} className="mx-auto mb-2 opacity-50" />
        <p>{t('common.noDigestData')}</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-slate-900">Weekly Digest Preview</h3>
          <p className="text-sm text-slate-500">{digest.week_start} - {digest.week_end}</p>
        </div>
        <Button 
          onClick={handleSendNow} 
          disabled={sending}
          className="btn-primary"
          size="sm"
        >
          <PaperPlaneTilt size={16} className="mr-1" />
          {sending ? 'Sending...' : 'Send Now'}
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-3">
        <div className="bg-blue-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-blue-600">{digest.stats.messages}</p>
          <p className="text-xs text-slate-500">Messages</p>
        </div>
        <div className="bg-green-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-green-600">{digest.stats.tasks_completed}</p>
          <p className="text-xs text-slate-500">Tasks Done</p>
        </div>
        <div className="bg-amber-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-amber-600">{digest.stats.decisions}</p>
          <p className="text-xs text-slate-500">Decisions</p>
        </div>
        <div className="bg-purple-50 rounded-lg p-3 text-center">
          <p className="text-2xl font-bold text-purple-600">{digest.stats.resources}</p>
          <p className="text-xs text-slate-500">Resources</p>
        </div>
      </div>

      {/* Highlights */}
      {digest.highlights?.length > 0 && (
        <div>
          <h4 className="font-medium text-slate-700 mb-2">Highlights</h4>
          <ul className="space-y-2">
            {digest.highlights.map((h, i) => (
              <li key={h.id || `highlight-${i}-${h.text?.substring(0, 20)}`} className="text-sm text-slate-600 pl-4 border-l-2 border-blue-200">
                {h.text}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Upcoming Meetings */}
      {digest.upcoming_meetings?.length > 0 && (
        <div>
          <h4 className="font-medium text-slate-700 mb-2">Upcoming Meetings</h4>
          <div className="space-y-2">
            {digest.upcoming_meetings.map((m) => (
              <div key={m.id || `meeting-${m.title}-${m.time}`} className="bg-amber-50 rounded-lg p-3 flex items-center gap-3">
                <Calendar size={20} className="text-amber-600" />
                <div>
                  <p className="font-medium text-slate-800">{m.title}</p>
                  <p className="text-sm text-amber-600">{m.time}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default DigestPreferences;
