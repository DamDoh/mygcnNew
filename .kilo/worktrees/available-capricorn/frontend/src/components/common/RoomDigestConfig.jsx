import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import DOMPurify from 'dompurify';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import api from '../../lib/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  EnvelopeSimple,
  Calendar,
  Clock,
  Gear,
  CheckCircle,
  XCircle,
  PaperPlaneTilt,
  CalendarBlank,
  CaretDown,
  TextT,
  Users,
  ChartBar,
  VideoCamera,
  FolderOpen,
  Warning,
  Trophy,
  Info,
  Eye,
  X
} from '@phosphor-icons/react';

const SECTIONS = [
  { key: 'activity_stats', label: 'Activity Statistics', icon: ChartBar, desc: 'Messages, tasks, and decision counts' },
  { key: 'top_contributors', label: 'Top Contributors', icon: Users, desc: 'Most active members this period' },
  { key: 'recent_decisions', label: 'Recent Decisions', icon: CheckCircle, desc: 'Votes and resolutions' },
  { key: 'upcoming_meetings', label: 'Upcoming Meetings', icon: VideoCamera, desc: 'Scheduled calls and events' },
  { key: 'new_resources', label: 'New Resources', icon: FolderOpen, desc: 'Recently added documents' },
  { key: 'overdue_tasks', label: 'Overdue Tasks', icon: Warning, desc: 'Tasks past their deadline' },
  { key: 'milestones', label: 'Milestones', icon: Trophy, desc: 'Achievements and progress' }
];

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

/**
 * RoomDigestConfig - Leader configuration for room-specific digest settings
 */
export const RoomDigestConfig = ({ roomId, isLeader = false }) => {
  const { t } = useTranslation();
  const [config, setConfig] = useState(null);
  const [schedule, setSchedule] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewHtml, setPreviewHtml] = useState('');
  const [previewData, setPreviewData] = useState(null);
  const [loadingPreview, setLoadingPreview] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, [roomId]);

  const fetchConfig = async () => {
    try {
      const [configRes, scheduleRes] = await Promise.all([
        api.get(`/council-rooms/${roomId}/digest/config`),
        api.get(`/council-rooms/${roomId}/digest/schedule`)
      ]);
      setConfig(configRes.data.config);
      setSchedule(scheduleRes.data);
    } catch (error) {
      console.error('Failed to fetch digest config:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchEmailPreview = async () => {
    if (!isLeader) return;
    
    setLoadingPreview(true);
    try {
      const response = await api.get(`/council-rooms/${roomId}/digest/email-preview`);
      setPreviewHtml(response.data.html);
      setPreviewData(response.data.preview_data);
      setPreviewOpen(true);
    } catch (error) {
      toast.error(t('toast.failed_to_load_email_preview'));
    } finally {
      setLoadingPreview(false);
    }
  };

  const updateConfig = async (updates) => {
    if (!isLeader) {
      toast.error(t('toast.only_leaders_can_update_digest_settings'));
      return;
    }
    
    setSaving(true);
    try {
      const response = await api.patch(`/council-rooms/${roomId}/digest/config`, updates);
      setConfig(response.data.config);
      toast.success(t('toast.digest_settings_updated'));
      
      // Refresh schedule after config change
      const scheduleRes = await api.get(`/council-rooms/${roomId}/digest/schedule`);
      setSchedule(scheduleRes.data);
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_update_settings'));
    } finally {
      setSaving(false);
    }
  };

  const toggleSection = (sectionKey) => {
    if (!isLeader) return;
    
    const newSections = {
      ...config.sections,
      [sectionKey]: !config.sections[sectionKey]
    };
    updateConfig({ sections: newSections });
  };

  if (loading) {
    return (
      <div className="p-4 text-center">
        <div className="animate-spin w-5 h-5 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
      </div>
    );
  }

  if (!config) return null;

  const nextDigestDate = schedule?.next_digest 
    ? new Date(schedule.next_digest).toLocaleString(undefined, {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    : 'Not scheduled';

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* Header - Always visible */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 flex items-center justify-between hover:bg-slate-50 transition-colors"
        data-testid="digest-config-toggle"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-purple-100 flex items-center justify-center">
            <EnvelopeSimple size={20} className="text-purple-600" />
          </div>
          <div className="text-left">
            <h4 className="font-medium text-slate-800">{t('digest.emailSettings')}</h4>
            <p className="text-sm text-slate-500">
              {config.enabled 
                ? `${config.frequency.charAt(0).toUpperCase() + config.frequency.slice(1)} • Next: ${nextDigestDate}`
                : 'Disabled'
              }
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {isLeader && (
            <Badge variant="outline" className="text-xs">
              <Gear size={12} className="mr-1" />
              {t('digest.leaderConfig')}
            </Badge>
          )}
          <CaretDown 
            size={18} 
            className={`text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`} 
          />
        </div>
      </button>

      {/* Expandable Content */}
      {expanded && (
        <div className="border-t border-slate-100 p-4 space-y-5">
          {/* Enable/Disable */}
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-700">Digest Emails</p>
              <p className="text-sm text-slate-500">Send periodic activity summaries to all members</p>
            </div>
            <Button
              variant={config.enabled ? 'default' : 'outline'}
              size="sm"
              onClick={() => updateConfig({ enabled: !config.enabled })}
              disabled={saving || !isLeader}
              className={config.enabled ? 'bg-green-600 hover:bg-green-700' : ''}
              data-testid="digest-enabled-toggle"
            >
              {config.enabled ? 'Enabled' : 'Disabled'}
            </Button>
          </div>

          {config.enabled && (
            <>
              {/* Frequency */}
              <div>
                <p className="font-medium text-slate-700 mb-2">Frequency</p>
                <div className="grid grid-cols-3 gap-2">
                  {['daily', 'weekly', 'monthly'].map((freq) => (
                    <button
                      key={freq}
                      onClick={() => updateConfig({ frequency: freq })}
                      disabled={saving || !isLeader}
                      className={`py-2 px-3 rounded-lg border text-sm font-medium transition-all ${
                        config.frequency === freq
                          ? 'border-purple-500 bg-purple-50 text-purple-700'
                          : 'border-slate-200 text-slate-600 hover:border-slate-300'
                      } ${!isLeader ? 'opacity-60 cursor-not-allowed' : ''}`}
                      data-testid={`room-freq-${freq}`}
                    >
                      {freq.charAt(0).toUpperCase() + freq.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {/* Send Day (for weekly) */}
              {config.frequency === 'weekly' && (
                <div>
                  <p className="font-medium text-slate-700 mb-2">Send On</p>
                  <div className="flex flex-wrap gap-2">
                    {DAYS.map((day) => (
                      <button
                        key={day}
                        onClick={() => updateConfig({ send_day: day.toLowerCase() })}
                        disabled={saving || !isLeader}
                        className={`py-1.5 px-3 rounded-full border text-xs font-medium transition-all ${
                          config.send_day?.toLowerCase() === day.toLowerCase()
                            ? 'border-purple-500 bg-purple-50 text-purple-700'
                            : 'border-slate-200 text-slate-600 hover:border-slate-300'
                        } ${!isLeader ? 'opacity-60 cursor-not-allowed' : ''}`}
                      >
                        {day.slice(0, 3)}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Send Day (for monthly) */}
              {config.frequency === 'monthly' && (
                <div>
                  <p className="font-medium text-slate-700 mb-2">Day of Month</p>
                  <select
                    value={config.send_day || 1}
                    onChange={(e) => updateConfig({ send_day: parseInt(e.target.value) })}
                    disabled={saving || !isLeader}
                    className="w-32 px-3 py-2 rounded-lg border border-slate-200 text-sm"
                  >
                    {Array.from({ length: 28 }, (_, i) => i + 1).map((day) => (
                      <option key={day} value={day}>{day}{getOrdinalSuffix(day)}</option>
                    ))}
                  </select>
                </div>
              )}

              {/* Send Time */}
              <div>
                <p className="font-medium text-slate-700 mb-2">Send Time (UTC)</p>
                <select
                  value={config.send_time || '09:00'}
                  onChange={(e) => updateConfig({ send_time: e.target.value })}
                  disabled={saving || !isLeader}
                  className="w-32 px-3 py-2 rounded-lg border border-slate-200 text-sm"
                >
                  {Array.from({ length: 24 }, (_, i) => {
                    const hour = i.toString().padStart(2, '0');
                    return (
                      <option key={i} value={`${hour}:00`}>{hour}:00</option>
                    );
                  })}
                </select>
              </div>

              {/* Sections Toggle */}
              <div>
                <p className="font-medium text-slate-700 mb-3">Include in Digest</p>
                <div className="space-y-2">
                  {SECTIONS.map(({ key, label, icon: Icon, desc }) => (
                    <button
                      key={key}
                      onClick={() => toggleSection(key)}
                      disabled={saving || !isLeader}
                      className={`w-full flex items-center gap-3 p-3 rounded-lg border transition-all ${
                        config.sections?.[key]
                          ? 'border-green-200 bg-green-50'
                          : 'border-slate-200 bg-slate-50'
                      } ${!isLeader ? 'opacity-60 cursor-not-allowed' : 'hover:border-slate-300'}`}
                      data-testid={`section-${key}`}
                    >
                      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                        config.sections?.[key] ? 'bg-green-100 text-green-600' : 'bg-slate-200 text-slate-500'
                      }`}>
                        <Icon size={16} />
                      </div>
                      <div className="flex-1 text-left">
                        <p className={`font-medium text-sm ${
                          config.sections?.[key] ? 'text-green-800' : 'text-slate-600'
                        }`}>
                          {label}
                        </p>
                        <p className="text-xs text-slate-500">{desc}</p>
                      </div>
                      {config.sections?.[key] ? (
                        <CheckCircle size={20} weight="fill" className="text-green-500" />
                      ) : (
                        <XCircle size={20} className="text-slate-300" />
                      )}
                    </button>
                  ))}
                </div>
              </div>

              {/* Custom Message */}
              <div>
                <p className="font-medium text-slate-700 mb-2">Custom Message (Optional)</p>
                <textarea
                  value={config.sections?.custom_message || ''}
                  onChange={(e) => updateConfig({ 
                    sections: { ...config.sections, custom_message: e.target.value } 
                  })}
                  disabled={saving || !isLeader}
                  placeholder={t('digest.personalNotePlaceholder')}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm resize-none h-20"
                  data-testid="custom-message-input"
                />
              </div>

              {/* Preview Button */}
              {isLeader && (
                <div className="pt-2 border-t border-slate-100">
                  <Button
                    onClick={fetchEmailPreview}
                    disabled={loadingPreview}
                    variant="outline"
                    className="w-full"
                    data-testid="preview-digest-btn"
                  >
                    <Eye size={16} className="mr-2" />
                    {loadingPreview ? t('digest.loadingPreview') : t('digest.previewDigest')}
                  </Button>
                </div>
              )}
            </>
          )}

          {!isLeader && (
            <div className="flex items-center gap-2 p-3 bg-amber-50 rounded-lg text-amber-700 text-sm">
              <Info size={16} />
              Only room leaders can modify these settings
            </div>
          )}
        </div>
      )}

      {/* Email Preview Dialog */}
      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-hidden p-0">
          <DialogHeader className="p-4 border-b border-slate-200 flex-row items-center justify-between">
            <div>
              <DialogTitle>{t('roomDigest.digestPreview')}</DialogTitle>
              {previewData && (
                <p className="text-sm text-slate-500 mt-1">
                  {previewData.room_title} • {previewData.period}
                </p>
              )}
            </div>
            <div className="flex items-center gap-2">
              {previewData && (
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1">
                    <ChartBar size={14} /> {previewData.stats?.messages || 0} msgs
                  </span>
                  <span className="flex items-center gap-1">
                    <CheckCircle size={14} /> {previewData.stats?.tasks_completed || 0} tasks
                  </span>
                  <span className="flex items-center gap-1">
                    <VideoCamera size={14} /> {previewData.meetings_count || 0} meetings
                  </span>
                </div>
              )}
            </div>
          </DialogHeader>
          
          <div className="overflow-auto max-h-[calc(90vh-100px)] bg-slate-100 p-4">
            {previewHtml ? (
              <div 
                className="bg-white rounded-lg shadow-lg mx-auto max-w-[650px]"
                dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(previewHtml) }}
              />
            ) : (
              <div className="text-center py-12 text-slate-500">
                Loading preview...
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

function getOrdinalSuffix(n) {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return s[(v - 20) % 10] || s[v] || s[0];
}

export default RoomDigestConfig;
