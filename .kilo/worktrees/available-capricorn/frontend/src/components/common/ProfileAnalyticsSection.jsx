import React, { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { profileAPI } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { UserAvatar } from './UserAvatar';
import { SectorBadge } from './SectorBadge';
import { formatRelativeTime, formatNumber, SECTORS } from '../../lib/utils';
import { Button } from '../ui/button';
import { Progress } from '../ui/progress';
import {
  Eye,
  Users,
  ChartLineUp,
  TrendUp,
  TrendDown,
  Quotes,
  Trophy,
  Handshake,
  Article,
  Calendar,
  Sparkle,
  ThumbsUp,
  Target,
  CaretRight,
  Info
} from '@phosphor-icons/react';

// Mini Chart Component for views trend
const MiniLineChart = ({ data, height = 60, color = '#D4AF37' }) => {
  if (!data || data.length === 0) return null;
  
  const maxValue = Math.max(...data.map(d => d.views), 1);
  const points = data.map((d, i) => {
    const x = (i / (data.length - 1 || 1)) * 100;
    const y = 100 - (d.views / maxValue) * 100;
    return `${x},${y}`;
  }).join(' ');
  
  return (
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{ height, width: '100%' }}>
      <defs>
        <linearGradient id="chartGradient" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor={color} stopOpacity="0.3" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon
        points={`0,100 ${points} 100,100`}
        fill="url(#chartGradient)"
      />
      <polyline
        points={points}
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
};

// Stat Card Component
const StatCard = ({ icon: Icon, label, value, subValue, trend, color = 'text-slate-600' }) => (
  <div className="gcn-card p-4">
    <div className="flex items-start justify-between">
      <div className={`p-2 rounded-lg ${color.replace('text-', 'bg-').replace('600', '100')}`}>
        <Icon size={20} className={color} weight="fill" />
      </div>
      {trend !== undefined && (
        <span className={`text-xs font-medium flex items-center gap-0.5 ${
          trend >= 0 ? 'text-green-600' : 'text-red-500'
        }`}>
          {trend >= 0 ? <TrendUp size={14} /> : <TrendDown size={14} />}
          {Math.abs(trend)}%
        </span>
      )}
    </div>
    <div className="mt-3">
      <p className="text-2xl font-bold text-slate-900">{formatNumber(value)}</p>
      <p className="text-sm text-slate-500">{label}</p>
      {subValue && <p className="text-xs text-slate-400 mt-0.5">{subValue}</p>}
    </div>
  </div>
);

// Viewer Card Component
const ViewerCard = ({ viewer }) => (
  <div className="flex items-center gap-3 p-3 hover:bg-slate-50 rounded-lg transition-colors">
    <UserAvatar user={viewer} size="sm" />
    <div className="flex-1 min-w-0">
      <p className="font-medium text-slate-900 truncate">{viewer.full_name}</p>
      <p className="text-xs text-slate-500 truncate">
        {viewer.headline || viewer.organization || 'GCN Member'}
      </p>
    </div>
    <div className="text-right">
      <p className="text-xs text-slate-400">{formatRelativeTime(viewer.viewed_at || viewer.last_viewed)}</p>
      {viewer.view_count > 1 && (
        <p className="text-xs text-amber-600">{viewer.view_count}x</p>
      )}
    </div>
  </div>
);

// Sector Distribution Bar
const SectorBar = ({ sector, count, maxCount }) => {
  const { t } = useTranslation();
  const sectorInfo = SECTORS[sector] || { name: sector, color: '#94a3b8' };
  const percentage = maxCount > 0 ? (count / maxCount) * 100 : 0;
  
  return (
    <div className="flex items-center gap-3">
      <div className="w-20 flex-shrink-0">
        <span 
          className="text-xs font-medium px-2 py-0.5 rounded"
          style={{ 
            backgroundColor: `${sectorInfo.color}20`,
            color: sectorInfo.color 
          }}
        >
          {t(`sectors.${sector}.shortName`, { defaultValue: sectorInfo.name?.split(' ')[0] || sector })}
        </span>
      </div>
      <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
        <div 
          className="h-full rounded-full transition-all duration-500"
          style={{ 
            width: `${percentage}%`,
            backgroundColor: sectorInfo.color 
          }}
        />
      </div>
      <span className="text-xs text-slate-500 w-8 text-right">{count}</span>
    </div>
  );
};

// Main Profile Analytics Component
export const ProfileAnalyticsSection = ({ userId }) => {
  const { user: currentUser } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState(30);
  const [showAllViewers, setShowAllViewers] = useState(false);

  const isOwner = currentUser?.id === userId;

  const fetchAnalytics = async () => {
    if (!isOwner) return;
    
    setLoading(true);
    try {
      const response = await profileAPI.getAnalytics(userId, period);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, [userId, period, isOwner]);

  if (!isOwner) {
    return (
      <div className="gcn-card p-8 text-center">
        <Eye size={40} className="mx-auto mb-3 text-slate-300" />
        <p className="text-slate-500">Analytics are only visible to the profile owner</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="gcn-card p-4 animate-pulse">
              <div className="h-10 w-10 bg-slate-200 rounded-lg" />
              <div className="mt-3 space-y-2">
                <div className="h-6 bg-slate-200 rounded w-16" />
                <div className="h-4 bg-slate-200 rounded w-24" />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="gcn-card p-8 text-center">
        <ChartLineUp size={40} className="mx-auto mb-3 text-slate-300" />
        <p className="text-slate-500">Unable to load analytics</p>
        <Button variant="link" onClick={fetchAnalytics} className="mt-2">
          Try again
        </Button>
      </div>
    );
  }

  const { views, recent_viewers, recommendations, engagement, sector_distribution } = analytics;
  const maxSectorCount = Math.max(...(sector_distribution?.map(s => s.count) || [0]), 1);

  return (
    <div className="space-y-6">
      {/* Period Selector */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
          <ChartLineUp size={22} className="text-amber-600" />
          Profile Analytics
        </h3>
        <div className="flex items-center gap-2 bg-slate-100 rounded-lg p-1">
          {[7, 30, 90].map(days => (
            <button
              key={days}
              onClick={() => setPeriod(days)}
              className={`px-3 py-1 text-sm rounded-md transition-colors ${
                period === days 
                  ? 'bg-white text-slate-900 shadow-sm' 
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {days}d
            </button>
          ))}
        </div>
      </div>

      {/* Overview Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          icon={Eye}
          label="Profile Views"
          value={views?.total || 0}
          subValue={`${views?.unique_viewers || 0} unique`}
          color="text-blue-600"
        />
        <StatCard
          icon={Users}
          label="Connections"
          value={engagement?.connections_count || 0}
          color="text-green-600"
        />
        <StatCard
          icon={Quotes}
          label="Recommendations"
          value={recommendations?.total_received || 0}
          subValue={`${recommendations?.success_rate || 0}% acceptance`}
          color="text-amber-600"
        />
        <StatCard
          icon={Trophy}
          label="Impact Points"
          value={engagement?.impact_points || 0}
          color="text-purple-600"
        />
      </div>

      {/* Views Chart */}
      {views?.by_day?.length > 0 && (
        <div className="gcn-card p-6">
          <h4 className="font-medium text-slate-900 mb-4">Views Over Time</h4>
          <div className="h-24">
            <MiniLineChart data={views.by_day} height={96} />
          </div>
          <div className="flex justify-between text-xs text-slate-400 mt-2">
            <span>{views.by_day[0]?.date}</span>
            <span>{views.by_day[views.by_day.length - 1]?.date}</span>
          </div>
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-6">
        {/* Recent Viewers */}
        <div className="gcn-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h4 className="font-medium text-slate-900 flex items-center gap-2">
              <Eye size={18} className="text-blue-500" />
              Who Viewed Your Profile
            </h4>
            {recent_viewers?.length > 0 && (
              <span className="text-xs text-slate-400">{views?.unique_viewers || 0} total</span>
            )}
          </div>
          
          {recent_viewers?.length > 0 ? (
            <div className="space-y-1">
              {recent_viewers.slice(0, showAllViewers ? 10 : 5).map(viewer => (
                <ViewerCard key={viewer.id} viewer={viewer} />
              ))}
              {recent_viewers.length > 5 && (
                <button
                  onClick={() => setShowAllViewers(!showAllViewers)}
                  className="w-full text-center text-sm text-amber-600 hover:text-amber-700 py-2"
                >
                  {showAllViewers ? 'Show less' : `Show ${recent_viewers.length - 5} more`}
                </button>
              )}
            </div>
          ) : (
            <div className="text-center py-8 text-slate-500">
              <Eye size={32} className="mx-auto mb-2 opacity-30" />
              <p className="text-sm">No profile views yet</p>
              <p className="text-xs mt-1">Share your profile to get discovered</p>
            </div>
          )}
        </div>

        {/* Sector Distribution */}
        <div className="gcn-card p-6">
          <h4 className="font-medium text-slate-900 mb-4 flex items-center gap-2">
            <Target size={18} className="text-purple-500" />
            Viewers by Sector
          </h4>
          
          {sector_distribution?.length > 0 ? (
            <div className="space-y-3">
              {sector_distribution.slice(0, 5).map(item => (
                <SectorBar 
                  key={item.sector} 
                  sector={item.sector} 
                  count={item.count}
                  maxCount={maxSectorCount}
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-slate-500">
              <Target size={32} className="mx-auto mb-2 opacity-30" />
              <p className="text-sm">Not enough data yet</p>
            </div>
          )}
        </div>
      </div>

      {/* Engagement Metrics */}
      <div className="gcn-card p-6">
        <h4 className="font-medium text-slate-900 mb-4 flex items-center gap-2">
          <Sparkle size={18} className="text-amber-500" />
          Engagement Overview
        </h4>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <Article size={24} className="mx-auto mb-2 text-cyan-500" />
            <p className="text-xl font-bold text-slate-900">{engagement?.solutions_count || 0}</p>
            <p className="text-xs text-slate-500">Solutions</p>
          </div>
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <Calendar size={24} className="mx-auto mb-2 text-rose-500" />
            <p className="text-xl font-bold text-slate-900">{engagement?.events_attended || 0}</p>
            <p className="text-xs text-slate-500">Events</p>
          </div>
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <Sparkle size={24} className="mx-auto mb-2 text-purple-500" />
            <p className="text-xl font-bold text-slate-900">{engagement?.skills_count || 0}</p>
            <p className="text-xs text-slate-500">Skills</p>
          </div>
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <ThumbsUp size={24} className="mx-auto mb-2 text-green-500" />
            <p className="text-xl font-bold text-slate-900">{engagement?.total_endorsements || 0}</p>
            <p className="text-xs text-slate-500">Endorsements</p>
          </div>
        </div>

        {/* Profile Completeness */}
        <div className="mt-6 p-4 from-amber-50 to-amber-100/50 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-slate-700">Profile Completeness</span>
            <span className="text-sm font-bold text-amber-600">{engagement?.profile_completeness || 0}%</span>
          </div>
          <Progress value={engagement?.profile_completeness || 0} className="h-2" />
          {engagement?.profile_completeness < 100 && (
            <p className="text-xs text-slate-500 mt-2 flex items-center gap-1">
              <Info size={12} />
              Complete your profile to increase visibility
            </p>
          )}
        </div>
      </div>

      {/* Recommendation Stats */}
      <div className="gcn-card p-6">
        <h4 className="font-medium text-slate-900 mb-4 flex items-center gap-2">
          <Quotes size={18} className="text-amber-500" />
          Recommendation Insights
        </h4>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <p className="text-2xl font-bold text-slate-900">{recommendations?.total_received || 0}</p>
            <p className="text-xs text-slate-500">Received</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-slate-900">{recommendations?.given || 0}</p>
            <p className="text-xs text-slate-500">Given</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-slate-900">{recommendations?.pending_to_write || 0}</p>
            <p className="text-xs text-slate-500">Pending to Write</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-amber-600">{recommendations?.success_rate || 0}%</p>
            <p className="text-xs text-slate-500">Request Success Rate</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProfileAnalyticsSection;
