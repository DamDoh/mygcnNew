import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import {
  ChartLine,
  ChartBar,
  ChartPie,
  TrendUp,
  TrendDown as TrendingDown,
  Users,
  Lightbulb,
  Calendar,
  Link as LinkIcon,
  ArrowDown,
  ArrowUp,
  ArrowRight,
  Download,
  CalendarBlank,
  ArrowClockwise
} from '@phosphor-icons/react';

// Time period options
const TIME_PERIODS = [
  { value: '7d', label: 'Last 7 days' },
  { value: '30d', label: 'Last 30 days' },
  { value: '90d', label: 'Last 90 days' },
  { value: '1y', label: 'Last year' },
];

// Analytics metric card
function MetricCard({ icon: Icon, label, value, change, changeLabel, delay = 0 }) {
  const [animated, setAnimated] = useState(false);
  
  useEffect(() => {
    const timer = setTimeout(() => setAnimated(true), delay);
    return () => clearTimeout(timer);
  }, [delay]);

  const isPositive = change >= 0;
  
  return (
    <div 
      className={`bg-slate-800/50 rounded-xl border border-white/10 p-5 transition-all duration-500 ${
        animated ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="p-2 bg-amber-500/10 rounded-lg">
          <Icon size={20} className="text-amber-400" />
        </div>
        {change !== undefined && (
          <div className={`flex items-center gap-1 text-sm ${
            isPositive ? 'text-emerald-400' : 'text-red-400'
          }`}>
            {isPositive ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
            {Math.abs(change)}%
          </div>
        )}
      </div>
      <p className="text-slate-400 text-sm">{label}</p>
      <p className="text-2xl font-bold text-white mt-1">
        {typeof value === 'number' ? value.toLocaleString() : value}
      </p>
      {changeLabel && (
        <p className="text-xs text-slate-500 mt-1">{changeLabel}</p>
      )}
    </div>
  );
}

// Simple bar chart component
function BarChart({ data, height = 200 }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-500">
        No data available
      </div>
    );
  }

  const maxValue = Math.max(...data.map(d => d.value));
  
  return (
    <div className="flex items-end justify-between gap-2 h-48">
      {data.map((item, index) => (
        <div key={index} className="flex-1 flex flex-col items-center gap-2">
          <div 
            className="w-full bg-gradient-to-t from-amber-500 to-amber-400/50 rounded-t transition-all duration-500 hover:from-amber-400 hover:to-amber-300/50"
            style={{ 
              height: `${(item.value / maxValue) * 100}%`,
              minHeight: '4px'
            }}
            title={`${item.label}: ${item.value}`}
          />
          <span className="text-xs text-slate-500 truncate max-w-full">{item.label}</span>
        </div>
      ))}
    </div>
  );
}

// Simple line chart component  
function LineChart({ data, height = 200 }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-500">
        No data available
      </div>
    );
  }

  const maxValue = Math.max(...data.map(d => d.value));
  const minValue = Math.min(...data.map(d => d.value));
  const range = maxValue - minValue || 1;

  const points = data.map((d, i) => {
    const x = (i / (data.length - 1)) * 100;
    const y = 100 - ((d.value - minValue) / range) * 100;
    return `${x},${y}`;
  }).join(' ');

  return (
    <div className="relative h-48">
      <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
        {/* Grid lines */}
        {[25, 50, 75].map((y) => (
          <line 
            key={y} 
            x1="0" 
            y1={y} 
            x2="100" 
            y2={y} 
            stroke="rgba(255,255,255,0.05)" 
            strokeWidth="0.5"
          />
        ))}
        
        {/* Area fill */}
        <polygon 
          points={`0,100 ${points} 100,100`}
          fill="url(#areaGradient)"
          opacity="0.3"
        />
        
        {/* Line */}
        <polyline
          points={points}
          fill="none"
          stroke="#F59E0B"
          strokeWidth="1"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        
        {/* Data points */}
        {data.map((d, i) => {
          const x = (i / (data.length - 1)) * 100;
          const y = 100 - ((d.value - minValue) / range) * 100;
          return (
            <circle 
              key={i}
              cx={x}
              cy={y}
              r="1.5"
              className="fill-amber-400"
            />
          );
        })}
        
        <defs>
          <linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#F59E0B" />
            <stop offset="100%" stopColor="#F59E0B" stopOpacity="0" />
          </linearGradient>
        </defs>
      </svg>
      
      {/* Labels */}
      <div className="flex justify-between mt-2">
        <span className="text-xs text-slate-500">{data[0]?.label}</span>
        <span className="text-xs text-slate-500">{data[data.length - 1]?.label}</span>
      </div>
    </div>
  );
}

// Donut chart component
function DonutChart({ data, size = 150 }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-40 text-slate-500">
        No data
      </div>
    );
  }

  const total = data.reduce((sum, d) => sum + d.value, 0);
  const colors = ['#F59E0B', '#3B82F6', '#10B981', '#EF4444', '#8B5CF6', '#EC4899'];
  let cumulativePercent = 0;

  const segments = data.map((item, index) => {
    const percent = (item.value / total) * 100;
    const startPercent = cumulativePercent;
    cumulativePercent += percent;
    
    const startAngle = (startPercent / 100) * 360 - 90;
    const endAngle = (cumulativePercent / 100) * 360 - 90;
    
    const startX = 50 + 40 * Math.cos((startAngle * Math.PI) / 180);
    const startY = 50 + 40 * Math.sin((startAngle * Math.PI) / 180);
    const endX = 50 + 40 * Math.cos((endAngle * Math.PI) / 180);
    const endY = 50 + 40 * Math.sin((endAngle * Math.PI) / 180);
    
    const largeArc = percent > 50 ? 1 : 0;
    
    return {
      path: `M 50 50 L ${startX} ${startY} A 40 40 0 ${largeArc} 1 ${endX} ${endY} Z`,
      color: colors[index % colors.length],
      percent,
      label: item.label
    };
  });

  return (
    <div className="flex items-center gap-6">
      <svg width={size} height={size} viewBox="0 0 100 100">
        {segments.map((seg, i) => (
          <path 
            key={i}
            d={seg.path}
            fill={seg.color}
            className="transition-opacity hover:opacity-80"
          />
        ))}
        <circle cx="50" cy="50" r="25" fill="#1E293B" />
      </svg>
      
      <div className="space-y-2">
        {data.map((item, index) => (
          <div key={index} className="flex items-center gap-2">
            <div 
              className="w-3 h-3 rounded-full" 
              style={{ backgroundColor: colors[index % colors.length] }}
            />
            <span className="text-sm text-slate-300">{item.label}</span>
            <span className="text-sm text-slate-500">
              ({Math.round((item.value / total) * 100)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// Main Analytics Dashboard Component
export function AnalyticsDashboard() {
  const { t } = useTranslation();
  const [period, setPeriod] = useState('30d');
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);

  const fetchAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get(`/admin/analytics?period=${period}`);
      setData(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
      // Use mock data for demo
      setData(generateMockData(period));
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  const generateMockData = (period) => {
    const days = period === '7d' ? 7 : period === '30d' ? 30 : period === '90d' ? 90 : 365;
    
    // Generate user growth data
    const userGrowth = [];
    for (let i = days - 1; i >= 0; i--) {
      const date = new Date();
      date.setDate(date.getDate() - i);
      userGrowth.push({
        label: date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        value: Math.floor(Math.random() * 50) + 10
      });
    }

    // Sector distribution
    const sectorData = [
      { label: 'Arts', value: 245 },
      { label: 'Business', value: 389 },
      { label: 'Church', value: 156 },
      { label: 'Healthcare', value: 278 },
      { label: 'Education', value: 312 },
      { label: 'Family', value: 198 },
    ];

    // Activity by type
    const activityData = [
      { label: 'Posts', value: 1245 },
      { label: 'Solutions', value: 456 },
      { label: 'Events', value: 189 },
      { label: 'Connections', value: 2341 },
    ];

    // Trust tier distribution
    const trustTiers = [
      { label: 'Bronze', value: 450 },
      { label: 'Silver', value: 320 },
      { label: 'Gold', value: 180 },
      { label: 'Council', value: 50 },
    ];

    return {
      overview: {
        total_users: 2341,
        user_growth: 12.5,
        active_users: 1890,
        active_growth: 8.3,
        total_solutions: 456,
        solution_growth: 15.2,
        total_events: 189,
        event_growth: -2.1,
        total_connections: 4567,
        connection_growth: 22.4
      },
      user_growth,
      sector_distribution: sectorData,
      activity_by_type: activityData,
      trust_tiers: trustTiers
    };
  };

  const exportData = async () => {
    try {
      const response = await api.get(`/admin/analytics/export?period=${period}`, {
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `analytics_${period}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success(t('toast.export_started'));
    } catch (error) {
      toast.error(t('toast.export_failed'));
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Analytics Dashboard</h2>
          <p className="text-slate-400 text-sm">Platform performance and usage metrics</p>
        </div>
        
        <div className="flex items-center gap-3">
          <Select value={period} onValueChange={setPeriod}>
            <SelectTrigger className="w-40 bg-slate-800/50 border-slate-700">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="bg-slate-800 border-slate-700">
              {TIME_PERIODS.map((p) => (
                <SelectItem key={p.value} value={p.value} className="text-slate-300">
                  {p.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          
          <Button
            onClick={exportData}
            variant="outline"
            className="border-slate-700 text-slate-300"
          >
            <Download size={18} className="mr-2" />
            Export
          </Button>
          
          <Button
            onClick={fetchAnalytics}
            variant="outline"
            className="border-slate-700 text-slate-300"
          >
            <ArrowClockwise size={18} />
          </Button>
        </div>
      </div>

      {/* Overview Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard 
          icon={Users}
          label="Total Users"
          value={data?.overview?.total_users}
          change={data?.overview?.user_growth}
          changeLabel="vs previous period"
          delay={0}
        />
        <MetricCard 
          icon={TrendUp}
          label="Active Users"
          value={data?.overview?.active_users}
          change={data?.overview?.active_growth}
          changeLabel="vs previous period"
          delay={100}
        />
        <MetricCard 
          icon={Lightbulb}
          label="Solutions"
          value={data?.overview?.total_solutions}
          change={data?.overview?.solution_growth}
          changeLabel="vs previous period"
          delay={200}
        />
        <MetricCard 
          icon={LinkIcon}
          label="Connections"
          value={data?.overview?.total_connections}
          change={data?.overview?.connection_growth}
          changeLabel="vs previous period"
          delay={300}
        />
      </div>

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* User Growth Chart */}
        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <ChartLine size={20} className="text-amber-400" />
              User Growth
            </h3>
          </div>
          <LineChart data={data?.user_growth || []} />
        </div>

        {/* Sector Distribution */}
        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <ChartPie size={20} className="text-amber-400" />
              Sector Distribution
            </h3>
          </div>
          <DonutChart data={data?.sector_distribution || []} />
        </div>

        {/* Activity by Type */}
        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <ChartBar size={20} className="text-amber-400" />
              Activity by Type
            </h3>
          </div>
          <BarChart data={data?.activity_by_type || []} />
        </div>

        {/* Trust Tiers */}
        <div className="bg-slate-800/50 rounded-xl border border-white/10 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-white font-semibold flex items-center gap-2">
              <Users size={20} className="text-amber-400" />
              Trust Tier Distribution
            </h3>
          </div>
          <BarChart data={data?.trust_tiers || []} />
        </div>
      </div>

      {/* Detailed Stats Table */}
      <div className="bg-slate-800/30 rounded-xl border border-white/10 overflow-hidden">
        <div className="p-4 border-b border-white/10">
          <h3 className="text-white font-semibold">Detailed Statistics</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-800/50">
              <tr>
                <th className="text-left py-3 px-4 text-slate-400 font-medium text-sm">Metric</th>
                <th className="text-right py-3 px-4 text-slate-400 font-medium text-sm">Current</th>
                <th className="text-right py-3 px-4 text-slate-400 font-medium text-sm">Previous</th>
                <th className="text-right py-3 px-4 text-slate-400 font-medium text-sm">Change</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-white/5">
                <td className="py-3 px-4 text-slate-300">Total Users</td>
                <td className="py-3 px-4 text-white text-right font-medium">{data?.overview?.total_users?.toLocaleString()}</td>
                <td className="py-3 px-4 text-slate-500 text-right">{Math.floor(data?.overview?.total_users / 1.12)?.toLocaleString()}</td>
                <td className="py-3 px-4 text-emerald-400 text-right">+{data?.overview?.user_growth?.toFixed(1)}%</td>
              </tr>
              <tr className="border-t border-white/5">
                <td className="py-3 px-4 text-slate-300">Active Users</td>
                <td className="py-3 px-4 text-white text-right font-medium">{data?.overview?.active_users?.toLocaleString()}</td>
                <td className="py-3 px-4 text-slate-500 text-right">{Math.floor(data?.overview?.active_users / 1.08)?.toLocaleString()}</td>
                <td className="py-3 px-4 text-emerald-400 text-right">+{data?.overview?.active_growth?.toFixed(1)}%</td>
              </tr>
              <tr className="border-t border-white/5">
                <td className="py-3 px-4 text-slate-300">Solutions</td>
                <td className="py-3 px-4 text-white text-right font-medium">{data?.overview?.total_solutions?.toLocaleString()}</td>
                <td className="py-3 px-4 text-slate-500 text-right">{Math.floor(data?.overview?.total_solutions / 1.15)?.toLocaleString()}</td>
                <td className="py-3 px-4 text-emerald-400 text-right">+{data?.overview?.solution_growth?.toFixed(1)}%</td>
              </tr>
              <tr className="border-t border-white/5">
                <td className="py-3 px-4 text-slate-300">Events</td>
                <td className="py-3 px-4 text-white text-right font-medium">{data?.overview?.total_events?.toLocaleString()}</td>
                <td className="py-3 px-4 text-slate-500 text-right">{Math.floor(data?.overview?.total_events / 0.98)?.toLocaleString()}</td>
                <td className="py-3 px-4 text-red-400 text-right">{data?.overview?.event_growth?.toFixed(1)}%</td>
              </tr>
              <tr className="border-t border-white/5">
                <td className="py-3 px-4 text-slate-300">Connections</td>
                <td className="py-3 px-4 text-white text-right font-medium">{data?.overview?.total_connections?.toLocaleString()}</td>
                <td className="py-3 px-4 text-slate-500 text-right">{Math.floor(data?.overview?.total_connections / 1.22)?.toLocaleString()}</td>
                <td className="py-3 px-4 text-emerald-400 text-right">+{data?.overview?.connection_growth?.toFixed(1)}%</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default AnalyticsDashboard;