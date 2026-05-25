import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { adminAPI } from '../../../lib/api';
import { useAuth } from '../../../context/AuthContext';
import { Navigation } from '../../common/Navigation';
import { Button } from '../../ui/button';
import { Card } from '../../ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../ui/select';
import {
  Users,
  Trophy,
  Pulse,
  ChartBar,
  ChartLineUp,
  Target,
  Star,
  ArrowUp,
  ArrowDown,
  Globe,
  Briefcase,
  Calendar,
  TrendDown
} from '@phosphor-icons/react';
import './AdminAnalyticsPage.css';

const AdminAnalyticsPage = () => {
  const { user } = useAuth();
  const { t } = useTranslation();
  const [period, setPeriod] = useState('30d');
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, [period]);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const response = await adminAPI.getAnalytics({ period });
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  const downloadAnalyticsExport = async (type, format, periodValue) => {
    const days = periodValue === '7d' ? 7 : periodValue === '90d' ? 90 : periodValue === '1y' ? 365 : 30;
    try {
      const token = localStorage.getItem('access_token');
      const url = `${process.env.REACT_APP_BACKEND_URL}/api/analytics/admin/export?format=${format}&type=${type}&days=${days}`;
      const res = await fetch(url, {
        headers: { Authorization: token ? `Bearer ${token}` : '' },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = `analytics_${type}_${days}d.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch (e) {
      console.error('Export failed', e);
      alert('Export failed: ' + e.message);
    }
  };

  const StatCard = ({ icon: Icon, label, value, growth, subtitle, color = 'text-blue-600', bgColor = 'bg-blue-50' }) => (
    <Card className="p-6 border-0 hover:shadow-md transition-all duration-300">
      <div className="flex items-start justify-between">
        <div className={`p-3 rounded-xl ${bgColor}`}>
          <Icon size={24} className={color} weight="fill" />
        </div>
        {growth !== undefined && (
          <div className={`flex items-center gap-1 text-sm font-medium ${
            growth >= 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {growth >= 0 ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
            {Math.abs(growth)}%
          </div>
        )}
      </div>
      <div className="mt-4">
        <p className="text-2xl font-bold text-slate-900">{value}</p>
        <p className="text-sm text-slate-500 mt-1">{label}</p>
        {subtitle && <p className="text-xs text-slate-400 mt-1">{subtitle}</p>}
      </div>
    </Card>
  );

  const ChartBar = ({ label, value, maxValue, color = 'bg-blue-500' }) => {
    const percentage = (value / maxValue) * 100;
    return (
      <div className="flex items-center gap-3">
        <div className="w-24 text-sm text-slate-600 truncate">{label}</div>
        <div className="flex-1 h-8 bg-slate-100 rounded-lg overflow-hidden">
          <div 
            className={`h-full ${color} rounded-lg transition-all duration-500`}
            style={{ width: `${percentage}%` }}
          ></div>
        </div>
        <div className="w-12 text-right text-sm font-medium text-slate-900">{value}</div>
      </div>
    );
  };

  const SectorChart = ({ data }) => {
    const items = data || [];
    const maxValue = Math.max(...items.map(d => d.value), 1);
    const colors = [
      'bg-blue-500', 'bg-green-500', 'bg-purple-500', 'bg-amber-500',
      'bg-pink-500', 'bg-cyan-500', 'bg-indigo-500', 'bg-teal-500'
    ];
    
    return (
      <div className="space-y-3">
        {items.map((item, i) => (
          <div key={i} className="flex items-center gap-3">
            <div className="w-24 text-sm text-slate-600">{item.label}</div>
            <div className="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
              <div 
                className={`h-full ${colors[i % colors.length]} rounded-full transition-all duration-500`}
                style={{ width: `${(item.value / maxValue) * 100}%` }}
              ></div>
            </div>
            <div className="w-12 text-right text-sm font-medium text-slate-900">{item.value}</div>
          </div>
        ))}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <div className="p-6 pt-20">
          <div className="animate-pulse space-y-6">
            <div className="h-8 w-48 bg-slate-200 rounded"></div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[1, 2, 3, 4].map(i => (
                <div key={i} className="h-24 bg-slate-200 rounded-xl"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <div className="p-6 pt-20 text-center">
          <p className="text-slate-500">Failed to load analytics</p>
        </div>
      </div>
    );
  }

  const overview = analytics.overview || {};

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]">
      
      <div className="admin-analytics-container">
        {/* Header */}
        <div className="admin-header">
          <div>
            <h1 className="admin-title">Platform Analytics</h1>
            <p className="admin-subtitle">Monitor platform performance and user engagement</p>
          </div>
          <div className="flex items-center gap-3">
            <Select value={period} onValueChange={setPeriod}>
              <SelectTrigger className="w-[140px]">
                <SelectValue placeholder="Select period" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="7d">Last 7 days</SelectItem>
                <SelectItem value="30d">Last 30 days</SelectItem>
                <SelectItem value="90d">Last 90 days</SelectItem>
                <SelectItem value="1y">Last year</SelectItem>
              </SelectContent>
            </Select>
            <Button
              variant="outline"
              size="sm"
              data-testid="analytics-export-summary-csv"
              onClick={() => downloadAnalyticsExport('summary', 'csv', period)}
            >
              Summary CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              data-testid="analytics-export-events-csv"
              onClick={() => downloadAnalyticsExport('events', 'csv', period)}
            >
              Events CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              data-testid="analytics-export-events-json"
              onClick={() => downloadAnalyticsExport('events', 'json', period)}
            >
              Events JSON
            </Button>
          </div>
        </div>

        {/* Overview Stats */}
        <div className="admin-section">
          <h2 className="section-title">Platform Overview</h2>
          <div className="stats-grid">
            <StatCard
              icon={Users}
              label="Total Users"
              value={(overview.total_users || 0).toLocaleString()}
              growth={overview.user_growth}
              color="text-blue-600"
              bgColor="bg-blue-50"
            />
            <StatCard
              icon={Pulse}
              label="Active Users"
              value={(overview.active_users || 0).toLocaleString()}
              growth={overview.active_growth}
              color="text-green-600"
              bgColor="bg-green-50"
            />
            <StatCard
              icon={Trophy}
              label="Solutions"
              value={(overview.total_solutions || 0).toLocaleString()}
              growth={overview.solution_growth}
              color="text-purple-600"
              bgColor="bg-purple-50"
            />
            <StatCard
              icon={Calendar}
              label="Events"
              value={(overview.total_events || 0).toLocaleString()}
              growth={overview.event_growth}
              color="text-amber-600"
              bgColor="bg-amber-50"
            />
            <StatCard
              icon={Globe}
              label="Connections"
              value={(overview.total_connections || 0).toLocaleString()}
              growth={overview.connection_growth}
              color="text-cyan-600"
              bgColor="bg-cyan-50"
            />
          </div>
        </div>

        {/* User Growth Chart */}
        <div className="admin-section">
          <h2 className="section-title">User Growth</h2>
          <Card className="p-6 border-0">
            <div className="space-y-4">
              {analytics.user_growth?.map((item, i) => (
                <div key={i} className="flex items-center gap-4">
                  <div className="w-20 text-sm text-slate-500">{item.label}</div>
                  <div className="flex-1">
                    <div className="h-8 bg-slate-100 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-gradient-to-r from-blue-500 to-cyan-500 rounded-full transition-all duration-500"
                        style={{ width: `${Math.min((item.value / 50) * 100, 100)}%` }}
                      ></div>
                    </div>
                  </div>
                  <div className="w-12 text-right text-sm font-medium text-slate-900">{item.value}</div>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Sector Distribution */}
        <div className="admin-section">
          <h2 className="section-title">User Distribution by Sector</h2>
          <Card className="p-6 border-0">
            <SectorChart data={analytics.sector_distribution} />
          </Card>
        </div>

        {/* Pulse by Type */}
        <div className="admin-section">
          <h2 className="section-title">Pulse Overview</h2>
          <div className="grid md:grid-cols-2 gap-6">
            <Card className="p-6 border-0">
              <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <ChartBar size={20} className="text-blue-500" />
                Platform Pulse
              </h3>
              <div className="space-y-4">
                {analytics.activity_by_type?.map((item, i) => (
                  <div key={i} className="flex items-center justify-between py-3 border-b border-slate-100 last:border-0">
                    <span className="text-slate-600">{item.label}</span>
                    <span className="font-medium text-slate-900">{item.value.toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-6 border-0">
              <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <Star size={20} className="text-amber-500" />
                Trust Tiers
              </h3>
              <div className="space-y-4">
                {analytics.trust_tiers?.map((item, i) => (
                  <div key={i} className="flex items-center justify-between py-3 border-b border-slate-100 last:border-0">
                    <span className="text-slate-600">{item.label}</span>
                    <span className="font-medium text-slate-900">{item.value.toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </div>

    </div>
  );
};

export default AdminAnalyticsPage;