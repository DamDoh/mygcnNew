import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import {
  ShieldCheck,
  ShieldWarning,
  LockKey,
  Warning,
  ArrowClockwise,
  Eye,
  WifiHigh,
  Fingerprint,
  UserCircleMinus,
  CaretDown,
  CaretUp,
  CheckCircle,
  XCircle,
  Clock,
  Bell,
  Envelope,
  SlackLogo,
  Gear,
  PaperPlaneTilt,
  Siren,
  ToggleLeft,
  ToggleRight,
  Prohibit,
  Plus,
  Trash,
  ListBullets,
  ShieldPlus,
  Timer,
} from '@phosphor-icons/react';

function ComplianceScore({ score }) {
  const circumference = 2 * Math.PI * 54;
  const offset = circumference - (score / 100) * circumference;
  const color = score >= 90 ? '#22c55e' : score >= 70 ? '#eab308' : '#ef4444';

  return (
    <div className="relative w-36 h-36 mx-auto">
      <svg viewBox="0 0 120 120" className="w-full h-full -rotate-90">
        <circle cx="60" cy="60" r="54" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
        <circle
          cx="60" cy="60" r="54" fill="none"
          stroke={color} strokeWidth="8" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          className="transition-all duration-1000 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold text-white">{score}%</span>
        <span className="text-[11px] text-slate-400 tracking-wide">COMPLIANCE</span>
      </div>
    </div>
  );
}

function ThreatCard({ icon: Icon, label, value24h, value7d, severity }) {
  const bg = {
    critical: 'from-red-500/15 to-red-900/10 border-red-500/25',
    warning: 'from-amber-500/15 to-amber-900/10 border-amber-500/25',
    info: 'from-blue-500/15 to-blue-900/10 border-blue-500/25',
  }[severity] || 'from-slate-500/15 to-slate-900/10 border-slate-500/25';

  const iconColor = {
    critical: 'text-red-400',
    warning: 'text-amber-400',
    info: 'text-blue-400',
  }[severity] || 'text-slate-400';

  return (
    <div className={`bg-gradient-to-br ${bg} border rounded-xl p-4`} data-testid={`threat-card-${label.toLowerCase().replace(/\s/g, '-')}`}>
      <div className="flex items-center gap-3 mb-3">
        <Icon size={22} className={iconColor} weight="duotone" />
        <span className="text-sm font-medium text-slate-300">{label}</span>
      </div>
      <div className="flex items-end gap-4">
        <div>
          <p className="text-2xl font-bold text-white">{value24h}</p>
          <p className="text-[10px] text-slate-500 uppercase tracking-wider">Last 24h</p>
        </div>
        <div className="pb-0.5">
          <p className="text-base text-slate-400 font-semibold">{value7d}</p>
          <p className="text-[10px] text-slate-500 uppercase tracking-wider">7 days</p>
        </div>
      </div>
    </div>
  );
}

function MiniBarChart({ data }) {
  if (!data || data.length === 0) return null;
  const maxVal = Math.max(...data.map(d => d.failed_logins + d.rate_limited), 1);

  return (
    <div className="flex items-end gap-1.5 h-28 w-full" data-testid="daily-threat-chart">
      {data.map((d, i) => {
        const failedH = (d.failed_logins / maxVal) * 100;
        const rateH = (d.rate_limited / maxVal) * 100;
        return (
          <div key={i} className="flex-1 flex flex-col items-center gap-0.5">
            <div className="w-full flex flex-col justify-end h-24 gap-[1px]">
              {d.rate_limited > 0 && (
                <div
                  className="bg-amber-500/70 rounded-t-sm w-full transition-all duration-500"
                  style={{ height: `${rateH}%`, minHeight: d.rate_limited > 0 ? '3px' : 0 }}
                  title={`Rate limited: ${d.rate_limited}`}
                />
              )}
              {d.failed_logins > 0 && (
                <div
                  className="bg-red-500/70 rounded-t-sm w-full transition-all duration-500"
                  style={{ height: `${failedH}%`, minHeight: d.failed_logins > 0 ? '3px' : 0 }}
                  title={`Failed: ${d.failed_logins}`}
                />
              )}
              {d.failed_logins === 0 && d.rate_limited === 0 && (
                <div className="bg-emerald-500/30 rounded-t-sm w-full" style={{ height: '3px' }} />
              )}
            </div>
            <span className="text-[9px] text-slate-500 mt-0.5">{d.date.split(' ')[1]}</span>
          </div>
        );
      })}
    </div>
  );
}

function EventRow({ event }) {
  const typeColor = {
    failed_login: 'bg-red-500/20 text-red-300',
    auth_rate_limited: 'bg-amber-500/20 text-amber-300',
    rate_limit_exceeded: 'bg-orange-500/20 text-orange-300',
    suspicious_input: 'bg-purple-500/20 text-purple-300',
  }[event.event_type] || 'bg-slate-500/20 text-slate-300';

  const typeLabel = {
    failed_login: 'Failed Login',
    auth_rate_limited: 'Auth Blocked',
    rate_limit_exceeded: 'Rate Limited',
    suspicious_input: 'Suspicious',
  }[event.event_type] || event.event_type;

  const timeAgo = (iso) => {
    if (!iso) return '';
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return `${Math.floor(hrs / 24)}d ago`;
  };

  return (
    <div className="flex items-center gap-3 py-2 border-b border-white/5 last:border-0">
      <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full whitespace-nowrap ${typeColor}`}>
        {typeLabel}
      </span>
      <span className="text-xs text-slate-400 font-mono truncate flex-1">
        {event.ip_address || 'N/A'}
      </span>
      <span className="text-xs text-slate-500 truncate max-w-[140px]">
        {event.endpoint || ''}
      </span>
      <span className="text-[10px] text-slate-500 whitespace-nowrap flex items-center gap-1">
        <Clock size={10} />
        {timeAgo(event.created_at)}
      </span>
    </div>
  );
}

export function SecurityDashboardPanel() {
  const { t } = useTranslation();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showAllEvents, setShowAllEvents] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const res = await api.get('/admin/security-dashboard');
      setData(res.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load security data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    if (!autoRefresh) return;
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [fetchData, autoRefresh]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20" data-testid="security-dashboard-loading">
        <div className="w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12 text-red-400" data-testid="security-dashboard-error">
        <ShieldWarning size={40} className="mx-auto mb-3 opacity-60" />
        <p>{error}</p>
      </div>
    );
  }

  const threats = data?.threats || {};
  const config = data?.security_config || {};
  const userSec = data?.user_security || {};
  const events = data?.recent_events || [];
  const displayedEvents = showAllEvents ? events : events.slice(0, 8);

  return (
    <div className="space-y-6" data-testid="security-dashboard">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-gradient-to-br from-emerald-500/20 to-emerald-600/10 rounded-xl border border-emerald-500/20">
            <ShieldCheck size={24} className="text-emerald-400" weight="duotone" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-white">Security Command Center</h2>
            <p className="text-xs text-slate-500">
              Last updated: {data?.last_updated ? new Date(data.last_updated).toLocaleTimeString() : 'N/A'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all ${
              autoRefresh
                ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/25'
                : 'bg-slate-800/50 text-slate-500 border border-white/5'
            }`}
            data-testid="auto-refresh-toggle"
          >
            <WifiHigh size={14} weight={autoRefresh ? 'fill' : 'regular'} />
            Live
          </button>
          <button
            onClick={fetchData}
            className="p-2 rounded-lg bg-slate-800/50 border border-white/5 text-slate-400 hover:text-white transition-colors"
            data-testid="refresh-security-btn"
          >
            <ArrowClockwise size={16} />
          </button>
        </div>
      </div>

      {/* Top Row: Compliance Score + Threat Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Compliance Score */}
        <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5 flex flex-col items-center justify-center" data-testid="compliance-score-card">
          <ComplianceScore score={data?.header_compliance?.score || 0} />
          <p className="text-xs text-slate-400 mt-3">Security Headers</p>
        </div>

        {/* Threat Cards */}
        <ThreatCard
          icon={LockKey}
          label="Failed Logins"
          value24h={threats.failed_logins_24h || 0}
          value7d={threats.failed_logins_7d || 0}
          severity={threats.failed_logins_24h > 10 ? 'critical' : threats.failed_logins_24h > 3 ? 'warning' : 'info'}
        />
        <ThreatCard
          icon={Warning}
          label="Rate Limited"
          value24h={threats.rate_limit_violations_24h || 0}
          value7d={threats.rate_limit_violations_7d || 0}
          severity={threats.rate_limit_violations_24h > 5 ? 'critical' : threats.rate_limit_violations_24h > 0 ? 'warning' : 'info'}
        />
        <ThreatCard
          icon={ShieldWarning}
          label="Auth Blocked"
          value24h={threats.blocked_auth_24h || 0}
          value7d={threats.blocked_auth_7d || 0}
          severity={threats.blocked_auth_24h > 5 ? 'critical' : threats.blocked_auth_24h > 0 ? 'warning' : 'info'}
        />
      </div>

      {/* Middle Row: Daily Chart + Security Config + User Auth Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Daily Threat Chart */}
        <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-1">7-Day Threat Trend</h3>
          <p className="text-[10px] text-slate-500 mb-4">
            <span className="inline-block w-2 h-2 bg-red-500/70 rounded-sm mr-1" />Failed logins
            <span className="inline-block w-2 h-2 bg-amber-500/70 rounded-sm ml-3 mr-1" />Rate limited
          </p>
          <MiniBarChart data={data?.daily_breakdown || []} />
        </div>

        {/* Security Configuration */}
        <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5" data-testid="security-config-panel">
          <h3 className="text-sm font-semibold text-white mb-3">Active Protections</h3>
          <div className="space-y-2">
            {[
              { label: 'HSTS', active: config.hsts_enabled, detail: '1 year + preload' },
              { label: 'CSP', active: config.csp_enabled, detail: 'Strict policy' },
              { label: 'CORS', active: config.cors_mode === 'restricted', detail: config.cors_mode },
              { label: 'Auth Rate Limit', active: true, detail: config.auth_rate_limit },
              { label: 'Global Rate Limit', active: true, detail: config.global_rate_limit },
              { label: 'WS Limit', active: true, detail: `${config.ws_max_connections} per user` },
              { label: 'AI Daily Cap', active: true, detail: `${config.ai_daily_limit} req/day` },
            ].map(({ label, active, detail }) => (
              <div key={label} className="flex items-center justify-between py-1">
                <div className="flex items-center gap-2">
                  {active ? (
                    <CheckCircle size={14} className="text-emerald-400" weight="fill" />
                  ) : (
                    <XCircle size={14} className="text-red-400" weight="fill" />
                  )}
                  <span className="text-xs text-slate-300">{label}</span>
                </div>
                <span className="text-[10px] text-slate-500 font-mono">{detail}</span>
              </div>
            ))}
          </div>
        </div>

        {/* User Auth Breakdown */}
        <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5" data-testid="user-auth-breakdown">
          <h3 className="text-sm font-semibold text-white mb-3">User Authentication</h3>
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-500/15 rounded-lg"><Eye size={18} className="text-blue-400" weight="duotone" /></div>
              <div className="flex-1">
                <p className="text-xs text-slate-400">Total Users</p>
                <p className="text-lg font-bold text-white">{userSec.total_users || 0}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-purple-500/15 rounded-lg"><LockKey size={18} className="text-purple-400" weight="duotone" /></div>
              <div className="flex-1">
                <p className="text-xs text-slate-400">OAuth Users</p>
                <p className="text-lg font-bold text-white">{userSec.oauth_users || 0}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-emerald-500/15 rounded-lg"><Fingerprint size={18} className="text-emerald-400" weight="duotone" /></div>
              <div className="flex-1">
                <p className="text-xs text-slate-400">Passkey Users</p>
                <p className="text-lg font-bold text-white">{userSec.passkey_users || 0}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-red-500/15 rounded-lg"><UserCircleMinus size={18} className="text-red-400" weight="duotone" /></div>
              <div className="flex-1">
                <p className="text-xs text-slate-400">Banned Users</p>
                <p className="text-lg font-bold text-white">{userSec.banned_users || 0}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Security Header Compliance Detail */}
      <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5" data-testid="header-compliance-detail">
        <h3 className="text-sm font-semibold text-white mb-3">Security Header Compliance</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-2">
          {(data?.header_compliance?.headers || []).map((h) => (
            <div
              key={h.name}
              className={`px-3 py-2 rounded-lg text-center ${
                h.status === 'active'
                  ? 'bg-emerald-500/10 border border-emerald-500/20'
                  : 'bg-red-500/10 border border-red-500/20'
              }`}
            >
              <p className="text-[10px] text-slate-400 truncate" title={h.name}>{h.name}</p>
              <p className={`text-xs font-semibold mt-0.5 ${h.status === 'active' ? 'text-emerald-400' : 'text-red-400'}`}>
                {h.status === 'active' ? 'Active' : 'Missing'}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Security Events */}
      <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl p-5" data-testid="recent-security-events">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white">Recent Security Events</h3>
          <span className="text-[10px] text-slate-500">{events.length} total</span>
        </div>
        {events.length === 0 ? (
          <div className="text-center py-8">
            <ShieldCheck size={32} className="mx-auto mb-2 text-emerald-400/40" />
            <p className="text-sm text-slate-500">No security events recorded. All clear.</p>
          </div>
        ) : (
          <>
            <div className="divide-y divide-white/5">
              {displayedEvents.map((ev, i) => (
                <EventRow key={i} event={ev} />
              ))}
            </div>
            {events.length > 8 && (
              <button
                onClick={() => setShowAllEvents(!showAllEvents)}
                className="mt-3 w-full text-center text-xs text-amber-400 hover:text-amber-300 flex items-center justify-center gap-1 transition-colors"
                data-testid="toggle-events-btn"
              >
                {showAllEvents ? <CaretUp size={14} /> : <CaretDown size={14} />}
                {showAllEvents ? 'Show less' : `Show all ${events.length} events`}
              </button>
            )}
          </>
        )}
      </div>

      {/* Alert Settings & History Section */}
      <AlertSettingsSection />

      {/* IP Ban Management */}
      <IpBanPanel />
    </div>
  );
}

function AlertToggle({ enabled, onToggle, label }) {
  return (
    <button
      onClick={onToggle}
      className="flex items-center gap-2 group"
      data-testid={`toggle-${label.toLowerCase().replace(/\s/g, '-')}`}
    >
      {enabled ? (
        <ToggleRight size={28} className="text-emerald-400" weight="fill" />
      ) : (
        <ToggleLeft size={28} className="text-slate-600" weight="fill" />
      )}
      <span className={`text-sm ${enabled ? 'text-slate-200' : 'text-slate-500'}`}>{label}</span>
    </button>
  );
}

function AlertHistoryRow({ alert }) {
  const severityStyle = {
    critical: 'bg-red-500/20 text-red-300 border-red-500/30',
    warning: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
    info: 'bg-blue-500/20 text-blue-300 border-blue-500/30',
  }[alert.severity] || 'bg-slate-500/20 text-slate-300 border-slate-500/30';

  const timeAgo = (iso) => {
    if (!iso) return '';
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return `${Math.floor(hrs / 24)}d ago`;
  };

  return (
    <div className="flex items-start gap-3 py-3 border-b border-white/5 last:border-0">
      <Siren size={16} className={alert.severity === 'critical' ? 'text-red-400 mt-0.5' : alert.severity === 'warning' ? 'text-amber-400 mt-0.5' : 'text-blue-400 mt-0.5'} weight="duotone" />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full border ${severityStyle}`}>
            {alert.severity}
          </span>
          <span className="text-xs text-slate-400 truncate">{alert.message}</span>
        </div>
        {alert.details && (
          <div className="flex gap-3 flex-wrap mt-1">
            {Object.entries(alert.details).map(([k, v]) => (
              <span key={k} className="text-[10px] text-slate-500">
                <span className="text-slate-600">{k}:</span> {String(v)}
              </span>
            ))}
          </div>
        )}
      </div>
      <span className="text-[10px] text-slate-600 whitespace-nowrap flex items-center gap-1 mt-0.5">
        <Clock size={10} />
        {timeAgo(alert.created_at)}
      </span>
    </div>
  );
}

function AlertSettingsSection() {
  const [settings, setSettings] = useState(null);
  const [alertHistory, setAlertHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [expanded, setExpanded] = useState(false);
  const [showHistory, setShowHistory] = useState(false);

  useEffect(() => {
    const fetch = async () => {
      try {
        const [settingsRes, historyRes] = await Promise.all([
          api.get('/admin/security-alerts/settings'),
          api.get('/admin/security-alerts/history?limit=20'),
        ]);
        setSettings(settingsRes.data);
        setAlertHistory(historyRes.data.alerts || []);
      } catch (err) {
        console.error('Failed to load alert settings:', err);
      } finally {
        setLoading(false);
      }
    };
    fetch();
  }, []);

  const updateSetting = async (key, value) => {
    const updated = { ...settings, [key]: value };
    setSettings(updated);
    setSaving(true);
    try {
      await api.put('/admin/security-alerts/settings', { [key]: value });
    } catch (err) {
      console.error('Failed to save alert setting:', err);
    } finally {
      setSaving(false);
    }
  };

  const updateThreshold = async (key, value) => {
    const num = parseInt(value, 10);
    if (isNaN(num) || num < 1) return;
    const newThresholds = { ...settings.thresholds, [key]: num };
    setSettings({ ...settings, thresholds: newThresholds });
    setSaving(true);
    try {
      await api.put('/admin/security-alerts/settings', { thresholds: newThresholds });
    } catch (err) {
      console.error('Failed to save threshold:', err);
    } finally {
      setSaving(false);
    }
  };

  const sendTestAlert = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.post('/admin/security-alerts/test');
      setTestResult(res.data);
      // Refresh history
      const historyRes = await api.get('/admin/security-alerts/history?limit=20');
      setAlertHistory(historyRes.data.alerts || []);
    } catch (err) {
      setTestResult({ message: 'Test failed', results: { error: err.response?.data?.detail || err.message } });
    } finally {
      setTesting(false);
    }
  };

  if (loading) return null;
  if (!settings) return null;

  return (
    <>
      {/* Alert Configuration */}
      <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl overflow-hidden" data-testid="alert-settings-panel">
        <button
          onClick={() => setExpanded(!expanded)}
          className="w-full flex items-center justify-between p-5 hover:bg-white/[0.02] transition-colors"
          data-testid="alert-settings-toggle"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-amber-500/20 to-amber-600/10 rounded-xl border border-amber-500/20">
              <Bell size={20} className="text-amber-400" weight="duotone" />
            </div>
            <div className="text-left">
              <h3 className="text-sm font-semibold text-white">Alert Configuration</h3>
              <p className="text-[11px] text-slate-500">
                {[
                  settings.email_enabled && 'Email',
                  settings.slack_enabled && 'Slack',
                  settings.inapp_enabled && 'In-App',
                ].filter(Boolean).join(' + ') || 'No channels active'}
                {saving && ' — Saving...'}
              </p>
            </div>
          </div>
          {expanded ? <CaretUp size={16} className="text-slate-400" /> : <CaretDown size={16} className="text-slate-400" />}
        </button>

        {expanded && (
          <div className="px-5 pb-5 space-y-5 border-t border-white/5 pt-4">
            {/* Notification Channels */}
            <div>
              <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider">Notification Channels</p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {/* Email */}
                <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Envelope size={16} className="text-blue-400" />
                      <span className="text-sm text-white font-medium">Email</span>
                    </div>
                    <AlertToggle
                      enabled={settings.email_enabled}
                      onToggle={() => updateSetting('email_enabled', !settings.email_enabled)}
                      label=""
                    />
                  </div>
                  <p className="text-[11px] text-slate-500">Sends HTML alerts to admin email addresses via Resend</p>
                </div>

                {/* Slack */}
                <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <SlackLogo size={16} className="text-purple-400" />
                      <span className="text-sm text-white font-medium">Slack</span>
                    </div>
                    <AlertToggle
                      enabled={settings.slack_enabled}
                      onToggle={() => updateSetting('slack_enabled', !settings.slack_enabled)}
                      label=""
                    />
                  </div>
                  {settings.slack_enabled && (
                    <input
                      type="url"
                      placeholder={t('securityDashboard.slackWebhookPlaceholder')}
                      value={settings.slack_webhook_url || ''}
                      onChange={(e) => setSettings({ ...settings, slack_webhook_url: e.target.value })}
                      onBlur={(e) => updateSetting('slack_webhook_url', e.target.value)}
                      className="w-full mt-2 px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-xs text-white placeholder:text-slate-600 focus:border-purple-500/50 focus:outline-none"
                      data-testid="slack-webhook-input"
                    />
                  )}
                  <p className="text-[11px] text-slate-500 mt-2">Post alerts to a Slack channel via webhook</p>
                </div>

                {/* In-App */}
                <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Bell size={16} className="text-amber-400" />
                      <span className="text-sm text-white font-medium">In-App</span>
                    </div>
                    <AlertToggle
                      enabled={settings.inapp_enabled}
                      onToggle={() => updateSetting('inapp_enabled', !settings.inapp_enabled)}
                      label=""
                    />
                  </div>
                  <p className="text-[11px] text-slate-500">Push notifications to admin users within the platform</p>
                </div>
              </div>
            </div>

            {/* Thresholds */}
            <div>
              <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider">Alert Thresholds</p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {[
                  { key: 'failed_logins_per_ip', label: 'Failed Logins / IP', icon: LockKey },
                  { key: 'failed_logins_global', label: 'Failed Logins Global', icon: Warning },
                  { key: 'rate_limit_violations', label: 'Rate Limit / IP', icon: ShieldWarning },
                  { key: 'auth_blocked', label: 'Auth Blocked', icon: XCircle },
                ].map(({ key, label, icon: Icon }) => (
                  <div key={key} className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                    <div className="flex items-center gap-2 mb-2">
                      <Icon size={14} className="text-slate-400" />
                      <span className="text-[11px] text-slate-400">{label}</span>
                    </div>
                    <input
                      type="number"
                      min="1"
                      value={settings.thresholds?.[key] || ''}
                      onChange={(e) => setSettings({
                        ...settings,
                        thresholds: { ...settings.thresholds, [key]: parseInt(e.target.value) || '' },
                      })}
                      onBlur={(e) => updateThreshold(key, e.target.value)}
                      className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-amber-500/50 focus:outline-none"
                      data-testid={`threshold-${key}`}
                    />
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-2 gap-3 mt-3">
                <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                  <div className="flex items-center gap-2 mb-2">
                    <Clock size={14} className="text-slate-400" />
                    <span className="text-[11px] text-slate-400">Detection Window (min)</span>
                  </div>
                  <input
                    type="number" min="1"
                    value={settings.window_minutes || ''}
                    onChange={(e) => setSettings({ ...settings, window_minutes: parseInt(e.target.value) || '' })}
                    onBlur={(e) => updateSetting('window_minutes', parseInt(e.target.value) || 15)}
                    className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-amber-500/50 focus:outline-none"
                    data-testid="window-minutes"
                  />
                </div>
                <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                  <div className="flex items-center gap-2 mb-2">
                    <Gear size={14} className="text-slate-400" />
                    <span className="text-[11px] text-slate-400">Cooldown Between Alerts (min)</span>
                  </div>
                  <input
                    type="number" min="1"
                    value={settings.cooldown_minutes || ''}
                    onChange={(e) => setSettings({ ...settings, cooldown_minutes: parseInt(e.target.value) || '' })}
                    onBlur={(e) => updateSetting('cooldown_minutes', parseInt(e.target.value) || 30)}
                    className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-amber-500/50 focus:outline-none"
                    data-testid="cooldown-minutes"
                  />
                </div>
              </div>
            </div>

            {/* Test Alert */}
            <div className="flex items-center gap-3 pt-2">
              <button
                onClick={sendTestAlert}
                disabled={testing}
                className="flex items-center gap-2 px-4 py-2 bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/25 text-amber-400 rounded-lg text-xs font-medium transition-colors disabled:opacity-50"
                data-testid="send-test-alert-btn"
              >
                {testing ? (
                  <div className="w-3.5 h-3.5 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
                ) : (
                  <PaperPlaneTilt size={14} />
                )}
                {testing ? 'Sending...' : 'Send Test Alert'}
              </button>
              {testResult && (
                <div className="flex items-center gap-2 text-xs">
                  <CheckCircle size={14} className="text-emerald-400" />
                  <span className="text-slate-400">
                    {Object.entries(testResult.results || {}).map(([k, v]) => `${k}: ${v}`).join(' | ')}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Alert History */}
      <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl overflow-hidden" data-testid="alert-history-panel">
        <button
          onClick={() => setShowHistory(!showHistory)}
          className="w-full flex items-center justify-between p-5 hover:bg-white/[0.02] transition-colors"
          data-testid="alert-history-toggle"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-red-500/20 to-red-600/10 rounded-xl border border-red-500/20">
              <Siren size={20} className="text-red-400" weight="duotone" />
            </div>
            <div className="text-left">
              <h3 className="text-sm font-semibold text-white">Alert History</h3>
              <p className="text-[11px] text-slate-500">{alertHistory.length} alerts recorded</p>
            </div>
          </div>
          {showHistory ? <CaretUp size={16} className="text-slate-400" /> : <CaretDown size={16} className="text-slate-400" />}
        </button>

        {showHistory && (
          <div className="px-5 pb-5 border-t border-white/5 pt-3">
            {alertHistory.length === 0 ? (
              <div className="text-center py-6">
                <ShieldCheck size={28} className="mx-auto mb-2 text-emerald-400/30" />
                <p className="text-xs text-slate-500">No alerts have been triggered yet</p>
              </div>
            ) : (
              <div className="divide-y divide-white/5 max-h-64 overflow-y-auto">
                {alertHistory.map((alert, i) => (
                  <AlertHistoryRow key={i} alert={alert} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}


function IpBanPanel() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [banIp, setBanIp] = useState('');
  const [banReason, setBanReason] = useState('');
  const [whitelistIp, setWhitelistIp] = useState('');
  const [whitelistNote, setWhitelistNote] = useState('');

  const fetchData = useCallback(async () => {
    try {
      const res = await api.get('/admin/ip-bans');
      setData(res.data);
    } catch (err) {
      console.error('Failed to load IP ban data:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const updateSetting = async (key, value) => {
    setData(prev => ({ ...prev, settings: { ...prev.settings, [key]: value } }));
    setSaving(true);
    try {
      await api.put('/admin/ip-bans/settings', { [key]: value });
    } catch (err) {
      console.error('Failed to save ban setting:', err);
    } finally {
      setSaving(false);
    }
  };

  const handleBan = async () => {
    if (!banIp.trim()) return;
    try {
      await api.post('/admin/ip-bans/ban', {
        ip_address: banIp.trim(),
        reason: banReason || 'Manually banned by admin',
      });
      setBanIp('');
      setBanReason('');
      fetchData();
    } catch (err) {
      console.error('Ban failed:', err);
    }
  };

  const handleUnban = async (ip) => {
    try {
      await api.post('/admin/ip-bans/unban', { ip_address: ip });
      fetchData();
    } catch (err) {
      console.error('Unban failed:', err);
    }
  };

  const handleWhitelist = async () => {
    if (!whitelistIp.trim()) return;
    try {
      await api.post('/admin/ip-bans/whitelist', {
        ip_address: whitelistIp.trim(),
        note: whitelistNote,
      });
      setWhitelistIp('');
      setWhitelistNote('');
      fetchData();
    } catch (err) {
      console.error('Whitelist failed:', err);
    }
  };

  const handleRemoveWhitelist = async (ip) => {
    try {
      await api.delete(`/admin/ip-bans/whitelist/${ip}`);
      fetchData();
    } catch (err) {
      console.error('Remove whitelist failed:', err);
    }
  };

  if (loading || !data) return null;
  const settings = data.settings || {};
  const activeBans = data.active_bans || [];
  const whitelist = data.whitelist || [];

  const timeRemaining = (expiresAt) => {
    if (!expiresAt) return '';
    const diff = new Date(expiresAt).getTime() - Date.now();
    if (diff <= 0) return 'Expired';
    const hrs = Math.floor(diff / 3600000);
    const mins = Math.floor((diff % 3600000) / 60000);
    return hrs > 0 ? `${hrs}h ${mins}m` : `${mins}m`;
  };

  return (
    <div className="bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-white/8 rounded-2xl overflow-hidden" data-testid="ip-ban-panel">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-5 hover:bg-white/[0.02] transition-colors"
        data-testid="ip-ban-toggle"
      >
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-red-500/20 to-orange-600/10 rounded-xl border border-red-500/20">
            <Prohibit size={20} className="text-red-400" weight="duotone" />
          </div>
          <div className="text-left">
            <h3 className="text-sm font-semibold text-white">IP Auto-Ban System</h3>
            <p className="text-[11px] text-slate-500">
              {settings.auto_ban_enabled ? 'Active' : 'Disabled'} — {activeBans.length} banned IP{activeBans.length !== 1 ? 's' : ''} — {whitelist.length} whitelisted
              {saving && ' — Saving...'}
            </p>
          </div>
        </div>
        {expanded ? <CaretUp size={16} className="text-slate-400" /> : <CaretDown size={16} className="text-slate-400" />}
      </button>

      {expanded && (
        <div className="px-5 pb-5 space-y-5 border-t border-white/5 pt-4">
          {/* Auto-Ban Settings */}
          <div>
            <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider">Auto-Ban Configuration</p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3 col-span-2 md:col-span-1 flex items-center justify-between">
                <span className="text-xs text-slate-300">Auto-Ban</span>
                <AlertToggle
                  enabled={settings.auto_ban_enabled}
                  onToggle={() => updateSetting('auto_ban_enabled', !settings.auto_ban_enabled)}
                  label=""
                />
              </div>
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                <div className="flex items-center gap-2 mb-2">
                  <Timer size={14} className="text-slate-400" />
                  <span className="text-[11px] text-slate-400">Ban Duration (hrs)</span>
                </div>
                <input
                  type="number" min="1"
                  value={settings.ban_duration_hours || ''}
                  onChange={(e) => setData(prev => ({
                    ...prev,
                    settings: { ...prev.settings, ban_duration_hours: parseInt(e.target.value) || '' },
                  }))}
                  onBlur={(e) => updateSetting('ban_duration_hours', parseInt(e.target.value) || 24)}
                  className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-red-500/50 focus:outline-none"
                  data-testid="ban-duration-input"
                />
              </div>
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                <div className="flex items-center gap-2 mb-2">
                  <LockKey size={14} className="text-slate-400" />
                  <span className="text-[11px] text-slate-400">Failed Login Ban</span>
                </div>
                <input
                  type="number" min="1"
                  value={settings.failed_login_ban_threshold || ''}
                  onChange={(e) => setData(prev => ({
                    ...prev,
                    settings: { ...prev.settings, failed_login_ban_threshold: parseInt(e.target.value) || '' },
                  }))}
                  onBlur={(e) => updateSetting('failed_login_ban_threshold', parseInt(e.target.value) || 20)}
                  className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-red-500/50 focus:outline-none"
                  data-testid="failed-login-ban-threshold"
                />
              </div>
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3">
                <div className="flex items-center gap-2 mb-2">
                  <Warning size={14} className="text-slate-400" />
                  <span className="text-[11px] text-slate-400">Rate Limit Ban</span>
                </div>
                <input
                  type="number" min="1"
                  value={settings.rate_limit_ban_threshold || ''}
                  onChange={(e) => setData(prev => ({
                    ...prev,
                    settings: { ...prev.settings, rate_limit_ban_threshold: parseInt(e.target.value) || '' },
                  }))}
                  onBlur={(e) => updateSetting('rate_limit_ban_threshold', parseInt(e.target.value) || 10)}
                  className="w-full px-3 py-1.5 bg-slate-800 border border-white/10 rounded-lg text-sm text-white text-center focus:border-red-500/50 focus:outline-none"
                  data-testid="rate-limit-ban-threshold"
                />
              </div>
            </div>
          </div>

          {/* Manual Ban + Active Bans */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Manual Ban */}
            <div>
              <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider flex items-center gap-2">
                <Prohibit size={12} /> Manual Ban
              </p>
              <div className="space-y-2">
                <input
                  type="text"
                  placeholder={t('security.ipPlaceholder')}
                  value={banIp}
                  onChange={(e) => setBanIp(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-900/70 border border-white/10 rounded-lg text-sm text-white placeholder:text-slate-600 focus:border-red-500/50 focus:outline-none"
                  data-testid="manual-ban-ip-input"
                />
                <input
                  type="text"
                  placeholder={t('security.reasonPlaceholder')}
                  value={banReason}
                  onChange={(e) => setBanReason(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-900/70 border border-white/10 rounded-lg text-sm text-white placeholder:text-slate-600 focus:border-red-500/50 focus:outline-none"
                  data-testid="manual-ban-reason-input"
                />
                <button
                  onClick={handleBan}
                  disabled={!banIp.trim()}
                  className="w-full px-4 py-2 bg-red-500/15 hover:bg-red-500/25 border border-red-500/25 text-red-400 rounded-lg text-xs font-medium transition-colors disabled:opacity-30 flex items-center justify-center gap-2"
                  data-testid="manual-ban-btn"
                >
                  <Prohibit size={14} /> Ban IP
                </button>
              </div>
            </div>

            {/* Whitelist */}
            <div>
              <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider flex items-center gap-2">
                <ShieldPlus size={12} /> Whitelist
              </p>
              <div className="space-y-2">
                <input
                  type="text"
                  placeholder={t('security.whitelistIp')}
                  value={whitelistIp}
                  onChange={(e) => setWhitelistIp(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-900/70 border border-white/10 rounded-lg text-sm text-white placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
                  data-testid="whitelist-ip-input"
                />
                <input
                  type="text"
                  placeholder={t('security.notePlaceholder')}
                  value={whitelistNote}
                  onChange={(e) => setWhitelistNote(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-900/70 border border-white/10 rounded-lg text-sm text-white placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
                  data-testid="whitelist-note-input"
                />
                <button
                  onClick={handleWhitelist}
                  disabled={!whitelistIp.trim()}
                  className="w-full px-4 py-2 bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/25 text-emerald-400 rounded-lg text-xs font-medium transition-colors disabled:opacity-30 flex items-center justify-center gap-2"
                  data-testid="whitelist-add-btn"
                >
                  <ShieldPlus size={14} /> Add to Whitelist
                </button>
              </div>
            </div>
          </div>

          {/* Active Bans List */}
          <div>
            <p className="text-xs text-slate-400 font-medium mb-2 uppercase tracking-wider flex items-center gap-2">
              <ListBullets size={12} /> Active Bans ({activeBans.length})
            </p>
            {activeBans.length === 0 ? (
              <div className="text-center py-4 bg-slate-900/30 rounded-xl">
                <CheckCircle size={20} className="mx-auto mb-1 text-emerald-400/40" />
                <p className="text-[11px] text-slate-500">No IP addresses currently banned</p>
              </div>
            ) : (
              <div className="space-y-1.5 max-h-48 overflow-y-auto">
                {activeBans.map((ban, i) => (
                  <div key={i} className="flex items-center gap-3 bg-red-500/5 border border-red-500/10 rounded-lg px-3 py-2">
                    <Prohibit size={14} className="text-red-400 flex-shrink-0" />
                    <span className="text-xs text-white font-mono flex-shrink-0">{ban.ip_address}</span>
                    <span className="text-[10px] text-slate-500 truncate flex-1">{ban.reason}</span>
                    <span className="text-[10px] text-amber-400 flex items-center gap-1 whitespace-nowrap">
                      <Timer size={10} />
                      {timeRemaining(ban.expires_at)}
                    </span>
                    <button
                      onClick={() => handleUnban(ban.ip_address)}
                      className="text-[10px] text-slate-500 hover:text-emerald-400 transition-colors px-2 py-0.5 border border-white/5 rounded"
                      data-testid={`unban-${ban.ip_address}`}
                    >
                      Unban
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Whitelist */}
          {whitelist.length > 0 && (
            <div>
              <p className="text-xs text-slate-400 font-medium mb-2 uppercase tracking-wider flex items-center gap-2">
                <ShieldPlus size={12} /> Whitelisted IPs ({whitelist.length})
              </p>
              <div className="space-y-1.5">
                {whitelist.map((wl, i) => (
                  <div key={i} className="flex items-center gap-3 bg-emerald-500/5 border border-emerald-500/10 rounded-lg px-3 py-2">
                    <ShieldPlus size={14} className="text-emerald-400 flex-shrink-0" />
                    <span className="text-xs text-white font-mono flex-shrink-0">{wl.ip_address}</span>
                    <span className="text-[10px] text-slate-500 truncate flex-1">{wl.note || ''}</span>
                    <span className="text-[10px] text-slate-600">{wl.added_by}</span>
                    <button
                      onClick={() => handleRemoveWhitelist(wl.ip_address)}
                      className="text-slate-600 hover:text-red-400 transition-colors"
                      data-testid={`remove-whitelist-${wl.ip_address}`}
                    >
                      <Trash size={12} />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
