import React, { useState, useEffect } from 'react';
import DOMPurify from 'dompurify';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Textarea } from '../ui/textarea';
import { Switch } from '../ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { toast } from 'sonner';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  ChartPieSlice,
  PaperPlaneTilt,
  Eye,
  CalendarBlank,
  Trophy,
  Users,
  Target,
  Lightning,
  Clock,
  CaretDown,
  CheckCircle,
  Gear,
  Robot,
  Pause,
  X
} from '@phosphor-icons/react';

/**
 * ImpactReportPanel - Generate and send monthly impact reports
 */
export const ImpactReportPanel = ({ roomId, isLeader = false }) => {
  const { t } = useTranslation();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewHtml, setPreviewHtml] = useState('');
  const [customNote, setCustomNote] = useState('');
  const [history, setHistory] = useState([]);
  
  // Auto-send config state
  const [autoConfig, setAutoConfig] = useState({
    auto_impact_reports: false,
    impact_report_day: 1,
    impact_report_note: ''
  });
  const [savingConfig, setSavingConfig] = useState(false);
  const [showAutoConfig, setShowAutoConfig] = useState(false);
  
  // Snooze state
  const [snoozeStatus, setSnoozeStatus] = useState(null);
  const [snoozing, setSnoozing] = useState(false);

  useEffect(() => {
    fetchReport();
    fetchHistory();
    if (isLeader) {
      fetchAutoConfig();
      fetchSnoozeStatus();
    }
  }, [roomId, isLeader]);

  const fetchReport = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/impact-report/preview`);
      setReport(response.data.report);
    } catch (error) {
      console.error('Failed to fetch report:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/impact-report/history`);
      setHistory(response.data.history || []);
    } catch (error) {
      console.error('Failed to fetch history:', error);
    }
  };

  const fetchAutoConfig = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/impact-report/auto-config`);
      setAutoConfig(response.data);
    } catch (error) {
      console.error('Failed to fetch auto config:', error);
    }
  };

  const fetchSnoozeStatus = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/impact-report/snooze-status`);
      setSnoozeStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch snooze status:', error);
    }
  };

  const handleSnooze = async (days) => {
    setSnoozing(true);
    try {
      await api.post(`/council-rooms/${roomId}/impact-report/snooze`, {
        snooze_days: days
      });
      toast.success(`Report snoozed by ${days} day(s)`);
      fetchSnoozeStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_snooze_report'));
    } finally {
      setSnoozing(false);
    }
  };

  const handleCancelSnooze = async () => {
    setSnoozing(true);
    try {
      await api.delete(`/council-rooms/${roomId}/impact-report/snooze`);
      toast.success(t('toast.snooze_cancelled'));
      fetchSnoozeStatus();
    } catch (error) {
      toast.error(t('toast.failed_to_cancel_snooze'));
    } finally {
      setSnoozing(false);
    }
  };

  const handlePreview = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/impact-report/email-preview`);
      setPreviewHtml(response.data.html);
      setPreviewOpen(true);
    } catch (error) {
      toast.error(t('toast.failed_to_load_preview'));
    }
  };

  const handleSend = async () => {
    if (!isLeader) {
      toast.error(t('toast.only_leaders_can_send_reports'));
      return;
    }
    
    setSending(true);
    try {
      await api.post(`/council-rooms/${roomId}/impact-report/send`, {
        custom_note: customNote
      });
      toast.success(t('success.reportSent'));
      setCustomNote('');
      fetchHistory();
    } catch (error) {
      toast.error(t('toast.failed_to_send_report'));
    } finally {
      setSending(false);
    }
  };

  const handleSaveAutoConfig = async () => {
    setSavingConfig(true);
    try {
      await api.put(`/council-rooms/${roomId}/impact-report/auto-config`, autoConfig);
      toast.success(t('success.preferencesUpdated'));
    } catch (error) {
      toast.error(t('toast.failed_to_save_configuration'));
    } finally {
      setSavingConfig(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-4 bg-slate-200 rounded w-1/3"></div>
          <div className="grid grid-cols-4 gap-4">
            <div className="h-16 bg-slate-100 rounded"></div>
            <div className="h-16 bg-slate-100 rounded"></div>
            <div className="h-16 bg-slate-100 rounded"></div>
            <div className="h-16 bg-slate-100 rounded"></div>
          </div>
        </div>
      </div>
    );
  }

  const metrics = report?.metrics || {};
  const lastSent = history[0]?.sent_at;
  const lastSentDate = lastSent ? new Date(lastSent).toLocaleDateString() : 'Never';

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 flex items-center justify-between hover:bg-slate-50 transition-colors"
        data-testid="impact-report-toggle"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-amber-100 flex items-center justify-center">
            <ChartPieSlice size={20} className="text-amber-600" />
          </div>
          <div className="text-left">
            <h4 className="font-medium text-slate-800">Monthly Impact Report</h4>
            <p className="text-sm text-slate-500">
              Last sent: {lastSentDate}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {isLeader && (
            <Badge className="bg-amber-100 text-amber-700">
              Leader Action
            </Badge>
          )}
          <CaretDown 
            size={18} 
            className={`text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`} 
          />
        </div>
      </button>

      {/* Expanded Content */}
      {expanded && report && (
        <div className="border-t border-slate-100 p-4 space-y-5">
          {/* Period */}
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <CalendarBlank size={16} />
            <span>Report Period: {report.report_period}</span>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-4 gap-3">
            <div className="bg-blue-50 rounded-lg p-3 text-center">
              <Users size={20} className="mx-auto text-blue-600 mb-1" />
              <p className="text-lg font-bold text-blue-800">{metrics.people_reached}</p>
              <p className="text-xs text-blue-600">People Reached</p>
            </div>
            <div className="bg-green-50 rounded-lg p-3 text-center">
              <Target size={20} className="mx-auto text-green-600 mb-1" />
              <p className="text-lg font-bold text-green-800">{metrics.tasks_completed}</p>
              <p className="text-xs text-green-600">Tasks Done</p>
            </div>
            <div className="bg-purple-50 rounded-lg p-3 text-center">
              <CheckCircle size={20} className="mx-auto text-purple-600 mb-1" />
              <p className="text-lg font-bold text-purple-800">{metrics.decisions_made}</p>
              <p className="text-xs text-purple-600">Decisions</p>
            </div>
            <div className="bg-amber-50 rounded-lg p-3 text-center">
              <Lightning size={20} className="mx-auto text-amber-600 mb-1" />
              <p className="text-lg font-bold text-amber-800">${metrics.funds_mobilized?.toLocaleString() || 0}</p>
              <p className="text-xs text-amber-600">Funds</p>
            </div>
          </div>

          {/* Achievements */}
          {report.achievements?.length > 0 && (
            <div>
              <h5 className="font-medium text-slate-700 mb-2 flex items-center gap-2">
                <Trophy size={16} className="text-amber-500" />
                Key Achievements
              </h5>
              <div className="space-y-2">
                {report.achievements.map((a) => (
                  <div key={`achievement-${a.title}`} className="flex items-start gap-2 text-sm">
                    <span>{a.emoji}</span>
                    <div>
                      <span className="font-medium text-slate-700">{a.title}</span>
                      {a.description && (
                        <span className="text-slate-500"> - {a.description}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Next Steps */}
          {report.next_steps?.length > 0 && (
            <div>
              <h5 className="font-medium text-slate-700 mb-2">Next Steps</h5>
              <ul className="space-y-1">
                {report.next_steps.slice(0, 4).map((step, idx) => (
                  <li key={`step-${idx}-${step.substring(0, 20)}`} className="flex items-center gap-2 text-sm text-slate-600">
                    <div className="w-1.5 h-1.5 rounded-full bg-blue-400"></div>
                    {step}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Custom Note */}
          {isLeader && (
            <div>
              <h5 className="font-medium text-slate-700 mb-2">Add Personal Note (Optional)</h5>
              <Textarea
                value={customNote}
                onChange={(e) => setCustomNote(e.target.value)}
                placeholder={t('impactReport.addMessage')}
                className="resize-none"
                rows={2}
              />
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <Button
              onClick={handlePreview}
              variant="outline"
              className="flex-1"
              data-testid="preview-impact-report-btn"
            >
              <Eye size={16} className="mr-2" />
              {t('impactReport.preview')}
            </Button>
            {isLeader && (
              <Button
                onClick={handleSend}
                disabled={sending}
                className="flex-1 btn-primary"
                data-testid="send-impact-report-btn"
              >
                <PaperPlaneTilt size={16} className="mr-2" />
                {sending ? t('common.loading') : t('impactReport.sendToTeam')}
              </Button>
            )}
          </div>

          {/* Auto-Send Configuration (Leaders Only) */}
          {isLeader && (
            <div className="pt-3 border-t border-slate-100">
              <button
                onClick={() => setShowAutoConfig(!showAutoConfig)}
                className="flex items-center justify-between w-full text-left"
              >
                <h5 className="font-medium text-slate-700 flex items-center gap-2">
                  <Robot size={16} className="text-blue-500" />
                  Auto-Send Configuration
                </h5>
                <CaretDown 
                  size={14} 
                  className={`text-slate-400 transition-transform ${showAutoConfig ? 'rotate-180' : ''}`}
                />
              </button>
              
              {showAutoConfig && (
                <div className="mt-3 space-y-4 bg-slate-50 rounded-lg p-4">
                  {/* Enable Auto-Send Toggle */}
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-slate-700">Enable Auto-Send</p>
                      <p className="text-xs text-slate-500">Automatically send reports each month</p>
                    </div>
                    <Switch
                      checked={autoConfig.auto_impact_reports}
                      onCheckedChange={(checked) => setAutoConfig({
                        ...autoConfig,
                        auto_impact_reports: checked
                      })}
                      data-testid="auto-send-toggle"
                    />
                  </div>

                  {/* Day Selection */}
                  {autoConfig.auto_impact_reports && (
                    <>
                      <div>
                        <label className="text-sm font-medium text-slate-700 block mb-1">
                          Send on day of month
                        </label>
                        <Select
                          value={String(autoConfig.impact_report_day)}
                          onValueChange={(val) => setAutoConfig({
                            ...autoConfig,
                            impact_report_day: parseInt(val)
                          })}
                        >
                          <SelectTrigger className="bg-white" data-testid="auto-send-day-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            {Array.from({ length: 28 }, (_, i) => i + 1).map(day => (
                              <SelectItem key={day} value={String(day)}>
                                {day === 1 ? '1st' : day === 2 ? '2nd' : day === 3 ? '3rd' : `${day}th`}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        <p className="text-xs text-slate-500 mt-1">
                          Report will be sent on this day each month
                        </p>
                      </div>

                      {/* Default Note */}
                      <div>
                        <label className="text-sm font-medium text-slate-700 block mb-1">
                          Default Note (Optional)
                        </label>
                        <Textarea
                          value={autoConfig.impact_report_note}
                          onChange={(e) => setAutoConfig({
                            ...autoConfig,
                            impact_report_note: e.target.value
                          })}
                          placeholder={t('impactReport.addNotePlaceholder')}
                          className="resize-none bg-white"
                          rows={2}
                        />
                      </div>

                      <Button
                        onClick={handleSaveAutoConfig}
                        disabled={savingConfig}
                        size="sm"
                        className="w-full"
                        data-testid="save-auto-config-btn"
                      >
                        <Gear size={14} className="mr-2" />
                        {savingConfig ? t('common.loading') : t('common.save')}
                      </Button>

                      {/* Snooze Section */}
                      <div className="pt-3 mt-3 border-t border-slate-200">
                        <h6 className="text-sm font-medium text-slate-700 mb-2 flex items-center gap-2">
                          <Pause size={14} className="text-sky-500" />
                          {t('impactReport.snooze.title')}
                        </h6>
                        
                        {snoozeStatus?.is_snoozed ? (
                          <div className="bg-sky-50 rounded-lg p-3 border border-sky-200">
                            <div className="flex items-center justify-between">
                              <div>
                                <p className="text-sm text-sky-800">
                                  {t('impactReport.snooze.snoozedTo')} {snoozeStatus.snoozed_to_day}
                                </p>
                                <p className="text-xs text-sky-600">
                                  {t('impactReport.snooze.originallyScheduled')} {snoozeStatus.original_send_day}
                                </p>
                              </div>
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={handleCancelSnooze}
                                disabled={snoozing}
                                className="text-sky-700 hover:text-sky-900 hover:bg-sky-100"
                                data-testid="cancel-snooze-btn"
                              >
                                <X size={14} className="mr-1" />
                                {t('impactReport.snooze.cancel')}
                              </Button>
                            </div>
                          </div>
                        ) : (
                          <div className="flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleSnooze(1)}
                              disabled={snoozing}
                              className="flex-1 border-sky-200 text-sky-700 hover:bg-sky-50"
                              data-testid="snooze-1-day-btn"
                            >
                              <Pause size={12} className="mr-1" />
                              {t('impactReport.snooze.snooze1Day')}
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleSnooze(2)}
                              disabled={snoozing}
                              className="flex-1 border-sky-200 text-sky-700 hover:bg-sky-50"
                              data-testid="snooze-2-days-btn"
                            >
                              <Pause size={12} className="mr-1" />
                              {t('impactReport.snooze.snooze2Days')}
                            </Button>
                          </div>
                        )}
                        <p className="text-xs text-slate-500 mt-2">
                          {t('impactReport.snooze.help')}
                        </p>
                      </div>
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {/* History */}
          {history.length > 0 && (
            <div className="pt-3 border-t border-slate-100">
              <h5 className="font-medium text-slate-700 mb-2 flex items-center gap-2">
                <Clock size={14} />
                Recent Reports
              </h5>
              <div className="space-y-2">
                {history.slice(0, 3).map((h) => (
                  <div key={h.id || h.sent_at} className="flex items-center justify-between text-sm">
                    <span className="text-slate-600">{h.report_period}</span>
                    <span className="text-slate-400">
                      {new Date(h.sent_at).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Email Preview Dialog */}
      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-hidden p-0">
          <DialogHeader className="p-4 border-b border-slate-200">
            <DialogTitle>{t('impactReport.reportPreview')}</DialogTitle>
            <p className="text-sm text-slate-500">{report?.report_period}</p>
          </DialogHeader>
          
          <div className="overflow-auto max-h-[calc(90vh-100px)] bg-slate-100 p-4">
            {previewHtml ? (
              <div 
                className="bg-white rounded-lg shadow-lg mx-auto max-w-[700px]"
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

export default ImpactReportPanel;
