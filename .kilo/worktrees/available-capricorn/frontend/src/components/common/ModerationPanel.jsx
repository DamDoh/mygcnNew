import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { formatRelativeTime, formatDate, SECTORS } from '../../lib/utils';
import { Button } from '../ui/button';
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
import { Textarea } from '../ui/textarea';
import { toast } from 'sonner';
import {
  Flag,
  Warning,
  CheckCircle,
  XCircle,
  Trash,
  Prohibit,
  Eye,
  CaretLeft,
  CaretRight,
  ChatCircle,
  Lightbulb,
  User,
  Clock,
  ShieldWarning,
  Funnel,
  ArrowClockwise
} from '@phosphor-icons/react';

// Reason labels and colors
const getReasonInfo = (t) => ({
  spam: { label: t('moderation.reasons.spam'), color: 'bg-yellow-500/20 text-yellow-400' },
  harassment: { label: t('moderation.reasons.harassment'), color: 'bg-red-500/20 text-red-400' },
  misinformation: { label: t('moderation.reasons.misinformation'), color: 'bg-orange-500/20 text-orange-400' },
  inappropriate: { label: t('moderation.reasons.inappropriate'), color: 'bg-pink-500/20 text-pink-400' },
  other: { label: t('moderation.reasons.other'), color: 'bg-slate-500/20 text-slate-400' }
});

// Content type icons
const TYPE_ICONS = {
  post: ChatCircle,
  solution: Lightbulb,
  user: User,
  comment: ChatCircle
};

// Status badge
function StatusBadge({ status }) {
  const styles = {
    pending: 'bg-amber-500/20 text-amber-400',
    reviewed: 'bg-blue-500/20 text-blue-400',
    actioned: 'bg-green-500/20 text-green-400',
    dismissed: 'bg-slate-500/20 text-slate-400'
  };
  
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium capitalize ${styles[status] || styles.pending}`}>
      {status}
    </span>
  );
}

// Report card component
function ReportCard({ report, onAction, onViewDetails }) {
  const { t } = useTranslation();
  const TypeIcon = TYPE_ICONS[report.content_type] || Flag;
  const REASON_INFO = getReasonInfo(t);
  const reasonInfo = REASON_INFO[report.reason] || REASON_INFO.other;
  
  return (
    <div data-testid={`report-card-${report.id}`} className="bg-slate-800/30 rounded-xl p-4 border border-white/5 hover:border-white/10 transition-colors">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className={`p-2 rounded-lg ${reasonInfo.color}`}>
            <TypeIcon size={20} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span data-testid={`report-reason-${report.id}`} className={`px-2 py-0.5 rounded text-xs font-medium ${reasonInfo.color}`}>
                {reasonInfo.label}
              </span>
              <span className="text-slate-500 text-xs capitalize">{report.content_type}</span>
              <StatusBadge status={report.status} />
            </div>
            <p data-testid={`report-preview-${report.id}`} className="text-white text-sm line-clamp-2 mb-2">
              {report.content_preview || 'Content preview unavailable'}
            </p>
            <div className="flex items-center gap-4 text-xs text-slate-500">
              <span>By: {report.content_author || 'Unknown'}</span>
              <span>Reported by: {report.reporter_name}</span>
              <span className="flex items-center gap-1">
                <Clock size={12} />
                {formatRelativeTime(report.created_at)}
              </span>
            </div>
          </div>
        </div>
        
        <div className="flex items-center gap-1 shrink-0">
          <button
            data-testid={`report-view-${report.id}`}
            onClick={() => onViewDetails(report)}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
            title={t('moderation.viewDetails')}
          >
            <Eye size={18} />
          </button>
          {report.status === 'pending' && (
            <>
              <button
                data-testid={`report-dismiss-${report.id}`}
                onClick={() => onAction(report.id, 'dismiss')}
                className="p-2 rounded-lg hover:bg-slate-500/20 text-slate-400 hover:text-slate-300 transition-colors"
                title={t('moderation.dismiss')}
              >
                <XCircle size={18} />
              </button>
              <button
                data-testid={`report-delete-${report.id}`}
                onClick={() => onAction(report.id, 'delete_content')}
                className="p-2 rounded-lg hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
                title={t('moderation.deleteContent')}
              >
                <Trash size={18} />
              </button>
              <button
                data-testid={`report-ban-${report.id}`}
                onClick={() => onAction(report.id, 'ban_user')}
                className="p-2 rounded-lg hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
                title={t('moderation.banAuthor')}
              >
                <Prohibit size={18} />
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// Report detail modal
function ReportDetailModal({ report, isOpen, onClose, onAction }) {
  const { t } = useTranslation();
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);

  if (!report) return null;

  const TypeIcon = TYPE_ICONS[report.content_type] || Flag;
  const REASON_INFO = getReasonInfo(t);
  const reasonInfo = REASON_INFO[report.reason] || REASON_INFO.other;
  const sectorInfo = report.content_author_details?.sector ? SECTORS[report.content_author_details.sector] : null;
  
  const handleAction = async (action) => {
    setLoading(true);
    await onAction(report.id, action, notes);
    setLoading(false);
    onClose();
  };
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-slate-900 border-white/10 text-white max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${reasonInfo.color}`}>
              <ShieldWarning size={24} />
            </div>
            <div>
              <h2 className="text-xl font-semibold">Report Details</h2>
              <p className="text-slate-400 text-sm font-normal">
                {report.content_type} reported for {reasonInfo.label.toLowerCase()}
              </p>
            </div>
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-6 mt-4">
          {/* Status & Meta */}
          <div className="flex items-center gap-4 flex-wrap">
            <StatusBadge status={report.status} />
            <span className="text-slate-500 text-sm">
              Reported {formatRelativeTime(report.created_at)}
            </span>
            {report.similar_reports_count > 0 && (
              <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded text-xs">
                +{report.similar_reports_count} similar reports
              </span>
            )}
          </div>
          
          {/* Content Preview */}
          <div className="bg-slate-800/50 rounded-xl p-4 border border-white/5">
            <div className="flex items-center gap-2 mb-3">
              <TypeIcon size={18} className="text-slate-400" />
              <h4 className="text-sm font-semibold text-slate-300">Reported Content</h4>
            </div>
            
            {report.content?.title && (
              <h5 className="text-white font-medium mb-2">{report.content.title}</h5>
            )}
            <p className="text-slate-300 text-sm whitespace-pre-wrap">
              {report.content?.content || report.content?.body || report.content_preview || 'Content not available'}
            </p>
            
            {report.content_author_details && (
              <div className="mt-4 pt-4 border-t border-white/5 flex items-center gap-3">
                <div 
                  className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-medium"
                  style={{ backgroundColor: sectorInfo?.color || '#666' }}
                >
                  {report.content_author_details.full_name?.charAt(0) || '?'}
                </div>
                <div>
                  <p className="text-white text-sm font-medium">{report.content_author_details.full_name}</p>
                  <p className="text-slate-500 text-xs">{report.content_author_details.email}</p>
                </div>
              </div>
            )}
          </div>
          
          {/* Report Details */}
          <div className="bg-slate-800/50 rounded-xl p-4 border border-white/5">
            <h4 className="text-sm font-semibold text-slate-300 mb-3">Report Information</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-400">Reason</span>
                <span className={`px-2 py-0.5 rounded text-xs ${reasonInfo.color}`}>{reasonInfo.label}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Reporter</span>
                <span className="text-white">{report.reporter_details?.full_name || report.reporter_name}</span>
              </div>
              {report.description && (
                <div className="pt-2">
                  <span className="text-slate-400 block mb-1">Description</span>
                  <p className="text-slate-300 bg-slate-700/50 rounded p-2 text-sm">{report.description}</p>
                </div>
              )}
            </div>
          </div>
          
          {/* Review History (if already reviewed) */}
          {report.reviewed_at && (
            <div className="bg-slate-800/50 rounded-xl p-4 border border-white/5">
              <h4 className="text-sm font-semibold text-slate-300 mb-3">Review History</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-400">Reviewed by</span>
                  <span className="text-white">{report.reviewer_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Action taken</span>
                  <span className="text-white capitalize">{report.action_taken}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Reviewed at</span>
                  <span className="text-white">{formatDate(report.reviewed_at)}</span>
                </div>
                {report.review_notes && (
                  <div className="pt-2">
                    <span className="text-slate-400 block mb-1">Notes</span>
                    <p className="text-slate-300 bg-slate-700/50 rounded p-2">{report.review_notes}</p>
                  </div>
                )}
              </div>
            </div>
          )}
          
          {/* Actions (only for pending reports) */}
          {report.status === 'pending' && (
            <div className="space-y-4 pt-4 border-t border-white/10">
              <div>
                <label className="text-sm text-slate-400 mb-2 block">Moderator Notes (optional)</label>
                <Textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder={t('moderation.addNotesPlaceholder')}
                  className="bg-slate-800/50 border-white/10 text-white"
                  rows={2}
                />
              </div>
              
              <div className="flex gap-2 flex-wrap">
                <Button
                  onClick={() => handleAction('dismiss')}
                  disabled={loading}
                  className="flex-1 bg-slate-700 hover:bg-slate-600 text-white"
                >
                  <XCircle size={16} className="mr-2" /> Dismiss Report
                </Button>
                <Button
                  onClick={() => handleAction('delete_content')}
                  disabled={loading}
                  variant="destructive"
                  className="flex-1"
                >
                  <Trash size={16} className="mr-2" /> Delete Content
                </Button>
                <Button
                  onClick={() => handleAction('ban_user')}
                  disabled={loading}
                  className="flex-1 bg-red-600 hover:bg-red-700 text-white"
                >
                  <Prohibit size={16} className="mr-2" /> Ban Author
                </Button>
              </div>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Stats card
function ModStatCard({ label, value, icon: Icon, color = "text-amber-400", testId }) {
  return (
    <div data-testid={testId} className="bg-slate-800/30 rounded-xl p-4 border border-white/5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-400 text-sm">{label}</p>
          <p data-testid={`${testId}-value`} className={`text-2xl font-bold ${color}`}>{value}</p>
        </div>
        <Icon size={24} className={color} weight="duotone" />
      </div>
    </div>
  );
}

// Main Moderation Panel component
export function ModerationPanel() {
  const { t } = useTranslation();
  const [reports, setReports] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState('pending');
  const [typeFilter, setTypeFilter] = useState('');
  const [reasonFilter, setReasonFilter] = useState('');
  const [selectedReport, setSelectedReport] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);

  const fetchReports = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page, limit: 10, status: statusFilter };
      if (typeFilter) params.content_type = typeFilter;
      if (reasonFilter) params.reason = reasonFilter;
      
      const response = await api.get('/admin/moderation/queue', { params });
      setReports(response.data.reports || []);
      setTotalPages(response.data.pages || 1);
      setTotal(response.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch reports:', error);
      toast.error(t('toast.failed_to_load_moderation_queue'));
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, typeFilter, reasonFilter]);

  const fetchStats = useCallback(async () => {
    try {
      const response = await api.get('/admin/moderation/stats');
      setStats(response.data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  }, []);

  useEffect(() => {
    fetchReports();
    fetchStats();
  }, [fetchReports, fetchStats]);

  const handleAction = async (reportId, action, notes = '') => {
    try {
      await api.put(`/admin/moderation/${reportId}`, { action, notes });
      toast.success(`Report ${action === t('toast.dismiss') ? t('toast.dismissed') : action === t('toast.delete_content') ? t('toast.content_deleted') : t('toast.action_taken')}`);
      fetchReports();
      fetchStats();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.action_failed'));
    }
  };

  const handleViewDetails = async (report) => {
    try {
      const response = await api.get(`/admin/moderation/${report.id}`);
      setSelectedReport(response.data);
      setDetailModalOpen(true);
    } catch (error) {
      toast.error(t('toast.failed_to_load_report_details'));
    }
  };

  return (
    <div data-testid="moderation-panel" className="space-y-6">
      {/* Stats Row */}
      {stats && (
        <div data-testid="moderation-stats" className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <ModStatCard testId="mod-stat-pending" label="Pending" value={stats.by_status?.pending || 0} icon={Warning} color="text-amber-400" />
          <ModStatCard testId="mod-stat-actioned" label="Actioned" value={stats.by_status?.actioned || 0} icon={CheckCircle} color="text-green-400" />
          <ModStatCard testId="mod-stat-dismissed" label="Dismissed" value={stats.by_status?.dismissed || 0} icon={XCircle} color="text-slate-400" />
          <ModStatCard testId="mod-stat-total" label="Total Reports" value={stats.total || 0} icon={Flag} color="text-blue-400" />
        </div>
      )}
      
      {/* Main Panel */}
      <div data-testid="moderation-queue" className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur-xl border border-white/10 rounded-2xl">
        {/* Header */}
        <div className="p-6 border-b border-white/10">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <ShieldWarning className="text-amber-400" />
              Moderation Queue
              {statusFilter === 'pending' && total > 0 && (
                <span data-testid="pending-count-badge" className="px-2 py-0.5 bg-amber-500/20 text-amber-400 rounded-full text-sm">
                  {total} pending
                </span>
              )}
            </h3>
            <button
              onClick={() => { fetchReports(); fetchStats(); }}
              className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
              title={t('common.refresh')}
            >
              <ArrowClockwise size={18} />
            </button>
          </div>
          
          {/* Filters */}
          <div className="flex flex-wrap gap-3">
            <Select value={statusFilter} onValueChange={(v) => { setStatusFilter(v); setPage(1); }}>
              <SelectTrigger className="w-[140px] bg-slate-800/50 border-white/10 text-white">
                <Funnel size={16} className="mr-2 text-slate-400" />
                <SelectValue placeholder={t('moderation.statusFilter')} />
              </SelectTrigger>
              <SelectContent className="bg-slate-800 border-white/10">
                <SelectItem value="pending">{t('moderation.pending')}</SelectItem>
                <SelectItem value="actioned">{t('moderation.actioned')}</SelectItem>
                <SelectItem value="dismissed">{t('moderation.dismissed')}</SelectItem>
                <SelectItem value="reviewed">{t('moderation.reviewed')}</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={typeFilter} onValueChange={(v) => { setTypeFilter(v === 'all' ? '' : v); setPage(1); }}>
              <SelectTrigger className="w-[140px] bg-slate-800/50 border-white/10 text-white">
                <SelectValue placeholder={t('moderation.contentTypeFilter')} />
              </SelectTrigger>
              <SelectContent className="bg-slate-800 border-white/10">
                <SelectItem value="all">{t('moderation.allTypes')}</SelectItem>
                <SelectItem value="post">{t('moderation.posts')}</SelectItem>
                <SelectItem value="solution">{t('moderation.solutions')}</SelectItem>
                <SelectItem value="user">{t('moderation.users')}</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={reasonFilter} onValueChange={(v) => { setReasonFilter(v === 'all' ? '' : v); setPage(1); }}>
              <SelectTrigger className="w-[150px] bg-slate-800/50 border-white/10 text-white">
                <SelectValue placeholder={t('moderation.reasonFilter')} />
              </SelectTrigger>
              <SelectContent className="bg-slate-800 border-white/10">
                <SelectItem value="all">{t('moderation.allReasons')}</SelectItem>
                <SelectItem value="spam">{t('moderation.spam')}</SelectItem>
                <SelectItem value="harassment">{t('moderation.harassment')}</SelectItem>
                <SelectItem value="misinformation">{t('moderation.misinformation')}</SelectItem>
                <SelectItem value="inappropriate">{t('moderation.inappropriate')}</SelectItem>
                <SelectItem value="other">{t('moderation.other')}</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
        
        {/* Reports List */}
        <div className="p-6">
          {loading ? (
            <div className="py-12 text-center">
              <div className="w-8 h-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin mx-auto" />
            </div>
          ) : reports.length === 0 ? (
            <div className="py-12 text-center">
              <CheckCircle size={48} className="mx-auto text-green-400 mb-3" />
              <p className="text-slate-400">No reports to review</p>
              <p className="text-slate-500 text-sm">All caught up!</p>
            </div>
          ) : (
            <div className="space-y-3">
              {reports.map((report) => (
                <ReportCard
                  key={report.id}
                  report={report}
                  onAction={handleAction}
                  onViewDetails={handleViewDetails}
                />
              ))}
            </div>
          )}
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
      </div>
      
      {/* Report Detail Modal */}
      <ReportDetailModal
        report={selectedReport}
        isOpen={detailModalOpen}
        onClose={() => setDetailModalOpen(false)}
        onAction={handleAction}
      />
    </div>
  );
}

export default ModerationPanel;
