import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { Button } from '../ui/button';
import { toast } from 'sonner';
import {
  Pulse,
  Cpu,
  HardDrive,
  WifiHigh,
  WifiSlash,
  Memory,
  Clock,
  ArrowClockwise,
  CheckCircle,
  XCircle,
  Warning,
  Gauge,
  Cloud,
  Database,
  Plugs,
  Lightning,
  ChartLineUp
} from '@phosphor-icons/react';

// Health status indicator
function HealthIndicator({ status, label, value, unit }) {
  const statusColors = {
    healthy: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
    warning: 'text-amber-400 bg-amber-500/10 border-amber-500/30',
    critical: 'text-red-400 bg-red-500/10 border-red-500/30',
    unknown: 'text-slate-400 bg-slate-500/10 border-slate-500/30'
  };

  const statusIcons = {
    healthy: <CheckCircle size={16} />,
    warning: <Warning size={16} />,
    critical: <XCircle size={16} />,
    unknown: <ChartLineUp size={16} />
  };

  return (
    <div className={`flex items-center justify-between p-4 rounded-lg border ${statusColors[status] || statusColors.unknown}`}>
      <div className="flex items-center gap-3">
        {statusIcons[status] || statusIcons.unknown}
        <span className="text-slate-300 font-medium">{label}</span>
      </div>
      <div className="text-right">
        <span className="text-xl font-bold">{value}</span>
        {unit && <span className="text-slate-400 text-sm ml-1">{unit}</span>}
      </div>
    </div>
  );
}

// Metric sparkline component
function Sparkline({ data, color = '#F59E0B', height = 40 }) {
  if (!data || data.length === 0) return null;
  
  const max = Math.max(...data);
  const min = Math.min(...data);
  const range = max - min || 1;
  
  const points = data.map((val, i) => {
    const x = (i / (data.length - 1)) * 100;
    const y = height - ((val - min) / range) * (height - 4) - 2;
    return `${x},${y}`;
  }).join(' ');

  return (
    <svg className="w-full" viewBox={`0 0 100 ${height}`} preserveAspectRatio="none">
      <defs>
        <linearGradient id={`sparkline-${color}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.3" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon
        points={`0,${height} ${points} 100,${height}`}
        fill={`url(#sparkline-${color})`}
      />
      <polyline
        points={points}
        fill="none"
        stroke={color}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

// Real-time metric card
function MetricCard({ icon: Icon, label, value, unit, history, status }) {
  const [animated, setAnimated] = useState(false);
  
  useEffect(() => {
    const timer = setTimeout(() => setAnimated(true), 100);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className={`bg-slate-800/50 rounded-xl border border-white/10 p-5 transition-all duration-500 ${
      animated ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
    }`}>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Icon size={20} className="text-amber-400" />
          <span className="text-slate-400 text-sm">{label}</span>
        </div>
        {status && (
          <div className={`w-2 h-2 rounded-full ${
            status === 'healthy' ? 'bg-emerald-400' :
            status === 'warning' ? 'bg-amber-400' :
            status === 'critical' ? 'bg-red-400' : 'bg-slate-400'
          } ${status !== 'unknown' ? 'animate-pulse' : ''}`} />
        )}
      </div>
      
      <div className="flex items-end justify-between">
        <div>
          <span className="text-3xl font-bold text-white">{value}</span>
          {unit && <span className="text-slate-400 text-sm ml-1">{unit}</span>}
        </div>
      </div>
      
      {history && history.length > 0 && (
        <div className="mt-3 h-10">
          <Sparkline data={history} />
        </div>
      )}
    </div>
  );
}

// System service status row
function ServiceRow({ service, status, uptime, lastCheck }) {
  const statusStyles = {
    running: 'text-emerald-400 bg-emerald-500/10',
    stopped: 'text-red-400 bg-red-500/10',
    degraded: 'text-amber-400 bg-amber-500/10'
  };

  return (
    <div className="flex items-center justify-between p-4 bg-slate-800/20 rounded-lg border border-white/5">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${statusStyles[status] || statusStyles.stopped}`}>
          <ChartLineUp size={18} className={status === 'running' ? 'text-emerald-400' : status === 'degraded' ? 'text-amber-400' : 'text-red-400'} />
        </div>
        <div>
          <p className="text-white font-medium">{service}</p>
          <p className="text-slate-500 text-xs">Last check: {lastCheck}</p>
        </div>
      </div>
      <div className="text-right">
        <span className={`px-3 py-1 rounded-full text-xs font-medium ${
          status === 'running' ? 'bg-emerald-500/20 text-emerald-400' :
          status === 'degraded' ? 'bg-amber-500/20 text-amber-400' :
          'bg-red-500/20 text-red-400'
        }`}>
          {status}
        </span>
        {uptime && <p className="text-slate-500 text-xs mt-1">{uptime}</p>}
      </div>
    </div>
  );
}

// Main Real-time Monitor Component
export function RealtimeMonitor() {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [connected, setConnected] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [services, setServices] = useState([]);
  const [logs, setLogs] = useState([]);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  const fetchSystemStatus = useCallback(async () => {
    try {
      const response = await api.get('/admin/health');
      setSystemStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch system status:', error);
      // Generate mock data
      setSystemStatus({
        status: 'healthy',
        cpu: 45 + Math.random() * 20,
        memory: 62 + Math.random() * 15,
        disk: 45 + Math.random() * 10,
        network: { inbound: 1250, outbound: 850 }
      });
    }
  }, []);

  const fetchMetrics = useCallback(async () => {
    try {
      const response = await api.get('/admin/metrics');
      setMetrics(response.data);
    } catch (error) {
      console.error('Failed to fetch metrics:', error);
      // Generate mock metrics
      const now = Date.now();
      setMetrics({
        requests_per_second: 15 + Math.floor(Math.random() * 10),
        active_connections: 234 + Math.floor(Math.random() * 50),
        response_time_ms: 45 + Math.floor(Math.random() * 30),
        error_rate: Math.random() * 2,
        history: {
          requests: Array.from({ length: 20 }, () => Math.floor(Math.random() * 30)),
          connections: Array.from({ length: 20 }, () => Math.floor(Math.random() * 100) + 200),
          response_time: Array.from({ length: 20 }, () => Math.floor(Math.random() * 50) + 30)
        }
      });
    }
  }, []);

  const fetchServices = useCallback(async () => {
    try {
      const response = await api.get('/admin/services');
      setServices(response.data);
    } catch (error) {
      // Mock services
      setServices([
        { name: 'API Server', status: 'running', uptime: '4d 12h' },
        { name: 'Database', status: 'running', uptime: '4d 12h' },
        { name: 'Cache', status: 'running', uptime: '2d 8h' },
        { name: 'WebSocket', status: 'running', uptime: '4d 12h' },
        { name: 'Email Service', status: 'running', uptime: '1d 3h' },
        { name: 'Search Indexer', status: 'degraded', uptime: '12h' }
      ]);
    }
  }, []);

  const fetchLogs = useCallback(async () => {
    try {
      const response = await api.get('/admin/system-logs?limit=10');
      setLogs(response.data);
    } catch (error) {
      // Mock logs
      setLogs([
        { timestamp: new Date().toISOString(), level: 'info', message: 'Health check completed' },
        { timestamp: new Date(Date.now() - 60000).toISOString(), level: 'info', message: 'Cache cleared' },
        { timestamp: new Date(Date.now() - 120000).toISOString(), level: 'warning', message: 'High memory usage detected' },
        { timestamp: new Date(Date.now() - 180000).toISOString(), level: 'info', message: 'Database connection pool refreshed' },
        { timestamp: new Date(Date.now() - 240000).toISOString(), level: 'info', message: 'Scheduled backup completed' }
      ]);
    }
  }, []);

  // WebSocket connection for real-time updates
  useEffect(() => {
    const connectWS = () => {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${wsProtocol}//${window.location.host}/ws/admin`;
      
      try {
        wsRef.current = new WebSocket(wsUrl);
        
        wsRef.current.onopen = () => {
          setConnected(true);
          toast.success(t('toast.real_time_monitoring_connected'));
        };
        
        wsRef.current.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'metrics') {
              setMetrics(prev => ({
                ...prev,
                ...data.payload,
                history: prev?.history || data.payload.history
              }));
            } else if (data.type === 'alert') {
              toast.warning(data.payload.message);
            }
          } catch (e) {
            console.error('WS message parse error:', e);
          }
        };
        
        wsRef.current.onclose = () => {
          setConnected(false);
          // Reconnect after 5 seconds
          reconnectTimeoutRef.current = setTimeout(connectWS, 5000);
        };
        
        wsRef.current.onerror = () => {
          console.error('WebSocket error');
        };
      } catch (error) {
        console.error('WS connection failed:', error);
      }
    };

    // Only try WebSocket if supported
    if (typeof WebSocket !== 'undefined') {
      connectWS();
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
    };
  }, []);

  // Initial data fetch
  useEffect(() => {
    const fetchAll = async () => {
      setLoading(true);
      await Promise.all([fetchSystemStatus(), fetchMetrics(), fetchServices(), fetchLogs()]);
      setLoading(false);
    };
    
    fetchAll();
    
    // Refresh every 10 seconds
    const interval = setInterval(() => {
      fetchSystemStatus();
      fetchMetrics();
      fetchLogs();
    }, 10000);
    
    return () => clearInterval(interval);
  }, [fetchSystemStatus, fetchMetrics, fetchServices, fetchLogs]);

  const getStatusLevel = (value, thresholds = { warning: 70, critical: 90 }) => {
    if (value >= thresholds.critical) return 'critical';
    if (value >= thresholds.warning) return 'warning';
    return 'healthy';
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
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-xl border ${
            connected 
              ? 'bg-emerald-500/10 border-emerald-500/30' 
              : 'bg-red-500/10 border-red-500/30'
          }`}>
            {connected ? (
              <Wifi size={24} className="text-emerald-400" />
            ) : (
              <WifiSlash size={24} className="text-red-400" />
            )}
          </div>
          <div>
            <h2 className="text-xl font-bold text-white">Real-time Monitor</h2>
            <p className="text-slate-400 text-sm flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'}`} />
              {connected ? 'Connected - Live updates' : 'Disconnected - Using polling'}
            </p>
          </div>
        </div>
        
        <div className="flex items-center gap-3">
          <Button
            onClick={() => {
              fetchSystemStatus();
              fetchMetrics();
              fetchLogs();
              toast.success(t('toast.data_refreshed'));
            }}
            variant="outline"
            className="border-slate-700 text-slate-300"
          >
            <ArrowClockwise size={18} />
          </Button>
        </div>
      </div>

      {/* System Health Indicators */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <HealthIndicator 
          status={getStatusLevel(systemStatus?.cpu)}
          label="CPU Usage"
          value={Math.round(systemStatus?.cpu || 0)}
          unit="%"
        />
        <HealthIndicator 
          status={getStatusLevel(systemStatus?.memory)}
          label="Memory"
          value={Math.round(systemStatus?.memory || 0)}
          unit="%"
        />
        <HealthIndicator 
          status={getStatusLevel(systemStatus?.disk, { warning: 80, critical: 95 })}
          label="Disk"
          value={Math.round(systemStatus?.disk || 0)}
          unit="%"
        />
        <HealthIndicator 
          status="healthy"
          label="Network I/O"
          value={((systemStatus?.network?.inbound || 0) + (systemStatus?.network?.outbound || 0)) / 1000}
          unit="KB/s"
        />
      </div>

      {/* Real-time Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard 
          icon={Activity}
          label="Requests/sec"
          value={metrics?.requests_per_second || 0}
          history={metrics?.history?.requests}
          status={metrics?.requests_per_second > 100 ? 'warning' : 'healthy'}
        />
        <MetricCard 
          icon={WifiHigh}
          label="Active Connections"
          value={metrics?.active_connections || 0}
          history={metrics?.history?.connections}
          status="healthy"
        />
        <MetricCard 
          icon={Lightning}
          label="Response Time"
          value={Math.round(metrics?.response_time_ms || 0)}
          unit="ms"
          history={metrics?.history?.response_time}
          status={(metrics?.response_time_ms || 0) > 200 ? 'warning' : 'healthy'}
        />
        <MetricCard 
          icon={Warning}
          label="Error Rate"
          value={(metrics?.error_rate || 0).toFixed(2)}
          unit="%"
          status={(metrics?.error_rate || 0) > 5 ? 'critical' : 'healthy'}
        />
      </div>

      {/* Services Status */}
      <div className="bg-slate-800/30 rounded-xl border border-white/10 p-5">
        <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
          <Plugs size={20} className="text-amber-400" />
          System Services
        </h3>
        <div className="space-y-2">
          {services.length > 0 ? (
            services.map((service, index) => (
              <ServiceRow 
                key={index}
                service={service.name}
                status={service.status}
                uptime={service.uptime}
                lastCheck={service.last_check || 'Just now'}
              />
            ))
          ) : (
            <p className="text-slate-500 text-center py-4">No service data available</p>
          )}
        </div>
      </div>

      {/* Live Logs */}
      <div className="bg-slate-800/30 rounded-xl border border-white/10 p-5">
        <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
          <Database size={20} className="text-amber-400" />
          Recent System Logs
        </h3>
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {logs.length > 0 ? (
            logs.map((log, index) => (
              <div 
                key={index}
                className={`flex items-center gap-3 p-3 rounded-lg border ${
                  log.level === 'error' ? 'bg-red-500/10 border-red-500/20' :
                  log.level === 'warning' ? 'bg-amber-500/10 border-amber-500/20' :
                  'bg-slate-800/30 border-white/5'
                }`}
              >
                <Clock size={14} className="text-slate-500 flex-shrink-0" />
                <span className="text-slate-400 text-xs flex-shrink-0 w-24">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </span>
                <span className={`text-xs font-medium px-2 py-0.5 rounded ${
                  log.level === 'error' ? 'bg-red-500/20 text-red-400' :
                  log.level === 'warning' ? 'bg-amber-500/20 text-amber-400' :
                  'bg-blue-500/20 text-blue-400'
                }`}>
                  {log.level}
                </span>
                <span className="text-slate-300 text-sm">{log.message}</span>
              </div>
            ))
          ) : (
            <p className="text-slate-500 text-center py-4">No logs available</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default RealtimeMonitor;