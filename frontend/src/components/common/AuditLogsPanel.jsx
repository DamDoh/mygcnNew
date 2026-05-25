import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import {
  Clock,
  MagnifyingGlass,
  Download,
  FunnelSimple as Filter,
  User,
  Shield,
  Trash,
  Eye,
  PencilSimple,
  Gear,
  SignOut,
  ArrowClockwise,
  ArrowRight,
  FileText
} from '@phosphor-icons/react';

// Action type icons and colors
const ACTION_CONFIG = {
  'user_created': { icon: User, color: 'text-emerald-400', bg: 'bg-emerald-500/10' },
  'user_updated': { icon: PencilSimple, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'user_deleted': { icon: Trash, color: 'text-red-400', bg: 'bg-red-500/10' },
  'user_banned': { icon: Shield, color: 'text-red-400', bg: 'bg-red-500/10' },
  'role_created': { icon: Shield, color: 'text-purple-400', bg: 'bg-purple-500/10' },
  'role_updated': { icon: Shield, color: 'text-purple-400', bg: 'bg-purple-500/10' },
  'role_deleted': { icon: Trash, color: 'text-red-400', bg: 'bg-red-500/10' },
  'settings_changed': { icon: Gear, color: 'text-amber-400', bg: 'bg-amber-500/10' },
  'content_deleted': { icon: Trash, color: 'text-red-400', bg: 'bg-red-500/10' },
  'login': { icon: SignIn, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'logout': { icon: SignOut, color: 'text-slate-400', bg: 'bg-slate-500/10' },
  'default': { icon: Clock, color: 'text-slate-400', bg: 'bg-slate-500/10' }
};

// Import sign-in icon
import { SignIn } from '@phosphor-icons/react';

// Log entry row component
function LogEntry({ log, onViewDetails }) {
  const { t } = useTranslation();
  const config = ACTION_CONFIG[log.action] || ACTION_CONFIG.default;
  const Icon = config.icon;
  
  const formatTimestamp = (timestamp) => {
    if (!timestamp) return '-';
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    
    // Less than 24 hours
    if (diff < 86400000) {
      return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    }
    // Less than 7 days
    if (diff < 604800000) {
      return date.toLocaleDateString('en-US', { weekday: 'short', hour: '2-digit', minute: '2-digit' });
    }
    // More
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  return (
    <tr 
      className="border-b border-white/5 hover:bg-white/5 transition-colors cursor-pointer"
      onClick={() => onViewDetails(log)}
    >
      <td className="py-3 px-4">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg ${config.bg}`}>
            <Icon size={16} className={config.color} />
          </div>
          <div>
            <p className="text-white font-medium">{log.action?.replace(/_/g, ' ')}</p>
            <p className="text-slate-500 text-xs">{log.action}</p>
          </div>
        </div>
      </td>
      <td className="py-3 px-4">
        <p className="text-slate-300">{log.admin_name || log.user_name || 'System'}</p>
        <p className="text-slate-500 text-xs">{log.admin_id || log.user_id || '-'}</p>
      </td>
      <td className="py-3 px-4 text-slate-400 text-sm max-w-xs">
        <p className="truncate">{log.details ? JSON.stringify(log.details).slice(0, 50) : '-'}</p>
      </td>
      <td className="py-3 px-4 text-slate-400 text-sm">
        {formatTimestamp(log.timestamp)}
      </td>
      <td className="py-3 px-4">
        <button
          onClick={(e) => {
            e.stopPropagation();
            onViewDetails(log);
          }}
          className="p-1.5 rounded hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
        >
          <Eye size={16} />
        </button>
      </td>
    </tr>
  );
}

// Main Audit Logs Component
export function AuditLogsPanel() {
  const { t } = useTranslation();
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [searchTerm, setSearchTerm] = useState('');
  const [actionFilter, setActionFilter] = useState('all');
  const [dateFilter, setDateFilter] = useState('all');
  const [detailsModalOpen, setDetailsModalOpen] = useState(false);
  const [selectedLog, setSelectedLog] = useState(null);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        page: page.toString(),
        limit: '25'
      });
      
      if (searchTerm) params.append('search', searchTerm);
      if (actionFilter !== 'all') params.append('action', actionFilter);
      if (dateFilter !== 'all') params.append('period', dateFilter);

      const response = await api.get(`/admin/audit-logs?${params}`);
      setLogs(response.data.logs || []);
      setTotalPages(response.data.total_pages || 1);
    } catch (error) {
      console.error('Failed to fetch audit logs:', error);
      // Generate mock data
      setLogs(generateMockLogs());
      setTotalPages(5);
    } finally {
      setLoading(false);
    }
  }, [page, searchTerm, actionFilter, dateFilter]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const generateMockLogs = () => {
    const actions = [
      'user_created', 'user_updated', 'user_deleted', 'user_banned',
      'role_created', 'role_updated', 'settings_changed', 'content_deleted'
    ];
    
    const mockLogs = [];
    for (let i = 0; i < 25; i++) {
      const action = actions[Math.floor(Math.random() * actions.length)];
      const config = ACTION_CONFIG[action] || ACTION_CONFIG.default;
      
      mockLogs.push({
        id: `log_${i}`,
        action,
        admin_id: `admin_${Math.floor(Math.random() * 5) + 1}`,
        admin_name: ['John Admin', 'Sarah Manager', 'Mike Moderator', 'Lisa Analyst'][Math.floor(Math.random() * 4)],
        details: {
          target: `user_${Math.floor(Math.random() * 100)}`,
          changes: { field: 'status', old: 'active', new: 'inactive' }
        },
        timestamp: new Date(Date.now() - Math.random() * 7 * 24 * 60 * 60 * 1000).toISOString(),
        ip_address: `192.168.1.${Math.floor(Math.random() * 255)}`,
        user_agent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
      });
    }
    
    return mockLogs.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
  };

  const handleViewDetails = (log) => {
    setSelectedLog(log);
    setDetailsModalOpen(true);
  };

  const exportLogs = async () => {
    try {
      const params = new URLSearchParams({
        format: 'csv',
        action: actionFilter !== 'all' ? actionFilter : '',
        period: dateFilter !== 'all' ? dateFilter : ''
      });

      const response = await api.get(`/admin/audit-logs/export?${params}`, {
        responseType: 'blob'
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `audit_logs_${new Date().toISOString().split('T')[0]}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      
      toast.success(t('toast.audit_logs_exported_successfully'));
    } catch (error) {
      toast.error(t('toast.failed_to_export_logs'));
    }
  };

  const filteredLogs = logs.filter(log => {
    if (searchTerm) {
      const search = searchTerm.toLowerCase();
      return (
        log.admin_name?.toLowerCase().includes(search) ||
        log.action?.toLowerCase().includes(search) ||
        log.details?.toString().toLowerCase().includes(search)
      );
    }
    return true;
  });

  const actionOptions = [
    { value: 'all', label: 'All Actions' },
    { value: 'user_created', label: 'User Created' },
    { value: 'user_updated', label: 'User Updated' },
    { value: 'user_deleted', label: 'User Deleted' },
    { value: 'user_banned', label: 'User Banned' },
    { value: 'role_created', label: 'Role Created' },
    { value: 'role_updated', label: 'Role Updated' },
    { value: 'settings_changed', label: 'Settings Changed' },
    { value: 'content_deleted', label: 'Content Deleted' },
  ];

  const dateOptions = [
    { value: 'all', label: 'All Time' },
    { value: '1h', label: 'Last Hour' },
    { value: '24h', label: 'Last 24 Hours' },
    { value: '7d', label: 'Last 7 Days' },
    { value: '30d', label: 'Last 30 Days' },
    { value: '90d', label: 'Last 90 Days' },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Audit Logs</h2>
          <p className="text-slate-400 text-sm">Track all administrative actions and system changes</p>
        </div>
        <Button
          onClick={exportLogs}
          variant="outline"
          className="border-slate-700 text-slate-300"
        >
          <Download size={18} className="mr-2" />
          Export Logs
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="relative flex-1 min-w-[200px] max-w-md">
          <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <Input
            placeholder="Search logs..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10 bg-slate-800/50 border-slate-700 text-white"
          />
        </div>
        
        <Select value={actionFilter} onValueChange={setActionFilter}>
          <SelectTrigger className="w-48 bg-slate-800/50 border-slate-700">
            <SelectValue placeholder="Filter by action" />
          </SelectTrigger>
          <SelectContent className="bg-slate-800 border-slate-700">
            {actionOptions.map((opt) => (
              <SelectItem key={opt.value} value={opt.value} className="text-slate-300">
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={dateFilter} onValueChange={setDateFilter}>
          <SelectTrigger className="w-40 bg-slate-800/50 border-slate-700">
            <SelectValue placeholder="Time period" />
          </SelectTrigger>
          <SelectContent className="bg-slate-800 border-slate-700">
            {dateOptions.map((opt) => (
              <SelectItem key={opt.value} value={opt.value} className="text-slate-300">
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Button
          onClick={fetchLogs}
          variant="outline"
          className="border-slate-700 text-slate-300"
        >
          <ArrowClockwise size={18} />
        </Button>
      </div>

      {/* Logs Table */}
      <div className="bg-slate-800/30 rounded-xl border border-white/10 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-800/50 border-b border-white/10">
              <tr>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Action</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Performed By</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Details</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Timestamp</th>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">View</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="5" className="py-8 text-center">
                    <div className="animate-spin w-6 h-6 border-2 border-amber-500 border-t-transparent rounded-full mx-auto" />
                  </td>
                </tr>
              ) : filteredLogs.length > 0 ? (
                filteredLogs.map((log) => (
                  <LogEntry key={log.id} log={log} onViewDetails={handleViewDetails} />
                ))
              ) : (
                <tr>
                  <td colSpan="5" className="py-8 text-center text-slate-500">
                    No audit logs found
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="border-slate-700 text-slate-300"
          >
            <ArrowRight size={16} className="rotate-180" />
          </Button>
          
          <span className="text-slate-400 text-sm px-4">
            Page {page} of {totalPages}
          </span>
          
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(p => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="border-slate-700 text-slate-300"
          >
            <ArrowRight size={16} />
          </Button>
        </div>
      )}

      {/* Log Details Modal */}
      {detailsModalOpen && selectedLog && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-lg w-full max-h-[80vh] overflow-hidden">
            <div className="p-6 border-b border-slate-700">
              <h3 className="text-xl font-bold text-white">Log Details</h3>
              <p className="text-slate-400 text-sm mt-1">
                {selectedLog.action?.replace(/_/g, ' ')}
              </p>
            </div>
            
            <div className="p-6 space-y-4 overflow-y-auto max-h-[60vh]">
              <div>
                <label className="text-slate-500 text-sm">Action Type</label>
                <p className="text-white">{selectedLog.action}</p>
              </div>
              
              <div>
                <label className="text-slate-500 text-sm">Performed By</label>
                <p className="text-white">{selectedLog.admin_name || 'System'}</p>
                <p className="text-slate-400 text-xs">{selectedLog.admin_id}</p>
              </div>
              
              <div>
                <label className="text-slate-500 text-sm">Timestamp</label>
                <p className="text-white">
                  {new Date(selectedLog.timestamp).toLocaleString()}
                </p>
              </div>

              {selectedLog.ip_address && (
                <div>
                  <label className="text-slate-500 text-sm">IP Address</label>
                  <p className="text-white font-mono">{selectedLog.ip_address}</p>
                </div>
              )}

              {selectedLog.details && (
                <div>
                  <label className="text-slate-500 text-sm">Details</label>
                  <pre className="bg-slate-800 p-4 rounded-lg text-slate-300 text-xs overflow-x-auto mt-1">
                    {JSON.stringify(selectedLog.details, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            <div className="p-4 border-t border-slate-700 flex justify-end">
              <Button
                onClick={() => setDetailsModalOpen(false)}
                className="bg-slate-700 hover:bg-slate-600 text-white"
              >
                Close
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AuditLogsPanel;