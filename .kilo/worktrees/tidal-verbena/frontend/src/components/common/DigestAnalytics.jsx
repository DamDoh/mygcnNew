import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Progress } from '../ui/progress';
import { toast } from 'sonner';
import api from '../../lib/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  ChartBar,
  EnvelopeOpen,
  CursorClick,
  Eye,
  CalendarBlank,
  TrendUp,
  TrendDown,
  Minus,
  ArrowRight,
  ChartLine
} from '@phosphor-icons/react';

/**
 * DigestAnalytics - Dashboard for digest email analytics
 */
export const DigestAnalytics = ({ roomId, isLeader = false }) => {
  const { t } = useTranslation();
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState(false);
  const [days, setDays] = useState(30);

  useEffect(() => {
    if (isLeader) {
      fetchAnalytics();
    }
  }, [roomId, days, isLeader]);

  const fetchAnalytics = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/digest/analytics?days=${days}`);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (!isLeader) return null;

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-4 bg-slate-200 rounded w-1/3"></div>
          <div className="grid grid-cols-3 gap-4">
            <div className="h-20 bg-slate-100 rounded"></div>
            <div className="h-20 bg-slate-100 rounded"></div>
            <div className="h-20 bg-slate-100 rounded"></div>
          </div>
        </div>
      </div>
    );
  }

  const summary = analytics?.summary || {};
  const openRate = summary.open_rate || 0;
  const clickRate = summary.click_rate || 0;

  const getTrendIcon = (rate) => {
    if (rate > 50) return <TrendUp size={14} className="text-green-500" />;
    if (rate > 20) return <Minus size={14} className="text-amber-500" />;
    return <TrendDown size={14} className="text-red-500" />;
  };

  const getRateColor = (rate) => {
    if (rate > 50) return 'text-green-600';
    if (rate > 20) return 'text-amber-600';
    return 'text-red-600';
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 flex items-center justify-between hover:bg-slate-50 transition-colors"
        data-testid="analytics-toggle"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
            <ChartBar size={20} className="text-blue-600" />
          </div>
          <div className="text-left">
            <h4 className="font-medium text-slate-800">Digest Analytics</h4>
            <p className="text-sm text-slate-500">
              {summary.total_sent || 0} sent • {openRate}% open rate
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-xs">
            Last {days} days
          </Badge>
          <ArrowRight 
            size={18} 
            className={`text-slate-400 transition-transform ${expanded ? 'rotate-90' : ''}`} 
          />
        </div>
      </button>

      {/* Expanded Content */}
      {expanded && (
        <div className="border-t border-slate-100 p-4 space-y-6">
          {/* Period Selector */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-500">Period:</span>
            {[7, 30, 90].map((d) => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                  days === d
                    ? 'bg-blue-100 text-blue-700'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {d} days
              </button>
            ))}
          </div>

          {/* Stats Grid */}
          <div className="grid grid-cols-3 gap-4">
            <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <EnvelopeOpen size={18} className="text-blue-600" />
                <span className="text-xs font-medium text-blue-600">Sent</span>
              </div>
              <p className="text-2xl font-bold text-blue-800">{summary.total_sent || 0}</p>
            </div>
            
            <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <Eye size={18} className="text-green-600" />
                <span className="text-xs font-medium text-green-600">Open Rate</span>
                {getTrendIcon(openRate)}
              </div>
              <p className={`text-2xl font-bold ${getRateColor(openRate)}`}>{openRate}%</p>
              <p className="text-xs text-slate-500 mt-1">{summary.total_opened || 0} opened</p>
            </div>
            
            <div className="bg-gradient-to-br from-purple-50 to-purple-100 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <CursorClick size={18} className="text-purple-600" />
                <span className="text-xs font-medium text-purple-600">Click Rate</span>
                {getTrendIcon(clickRate)}
              </div>
              <p className={`text-2xl font-bold ${getRateColor(clickRate)}`}>{clickRate}%</p>
              <p className="text-xs text-slate-500 mt-1">{summary.total_clicks || 0} clicks</p>
            </div>
          </div>

          {/* Click Breakdown */}
          {Object.keys(analytics?.click_breakdown || {}).length > 0 && (
            <div>
              <h5 className="font-medium text-slate-700 mb-3">Click Breakdown</h5>
              <div className="space-y-2">
                {Object.entries(analytics.click_breakdown).map(([type, count]) => (
                  <div key={type} className="flex items-center gap-3">
                    <span className="text-sm text-slate-600 capitalize w-32">{type.replace('_', ' ')}</span>
                    <div className="flex-1">
                      <Progress 
                        value={(count / (summary.total_clicks || 1)) * 100} 
                        className="h-2"
                      />
                    </div>
                    <span className="text-sm font-medium text-slate-700">{count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Daily Chart Placeholder */}
          {analytics?.daily_stats?.length > 0 && (
            <div>
              <h5 className="font-medium text-slate-700 mb-3">Daily Activity</h5>
              <div className="flex items-end gap-1 h-24">
                {analytics.daily_stats.slice(-14).map((day) => {
                  const maxSent = Math.max(...analytics.daily_stats.map(d => d.sent || 0));
                  const height = maxSent > 0 ? ((day.sent || 0) / maxSent) * 100 : 0;
                  return (
                    <div key={day.date} className="flex-1 flex flex-col items-center gap-1">
                      <div 
                        className="w-full bg-blue-200 rounded-t transition-all hover:bg-blue-300"
                        style={{ height: `${Math.max(height, 4)}%` }}
                        title={`${day.date}: ${day.sent} sent, ${day.opened} opened`}
                      >
                        {day.opened > 0 && (
                          <div 
                            className="w-full bg-green-400 rounded-t"
                            style={{ height: `${(day.opened / (day.sent || 1)) * 100}%` }}
                          />
                        )}
                      </div>
                      {i % 3 === 0 && (
                        <span className="text-[10px] text-slate-400 truncate">
                          {day.date?.slice(5)}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
              <div className="flex items-center gap-4 mt-2 text-xs text-slate-500">
                <span className="flex items-center gap-1">
                  <div className="w-3 h-3 rounded bg-blue-200"></div> Sent
                </span>
                <span className="flex items-center gap-1">
                  <div className="w-3 h-3 rounded bg-green-400"></div> Opened
                </span>
              </div>
            </div>
          )}

          {/* No Data State */}
          {(!analytics?.daily_stats || analytics.daily_stats.length === 0) && (
            <div className="text-center py-6 text-slate-500">
              <ChartLine size={40} className="mx-auto mb-2 opacity-30" />
              <p className="text-sm">{t('common.noDigestData')}</p>
              <p className="text-xs text-slate-400">Analytics will appear after digests are sent</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default DigestAnalytics;
