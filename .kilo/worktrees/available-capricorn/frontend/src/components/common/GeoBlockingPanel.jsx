import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { toast } from 'sonner';
import {
  Globe,
  ShieldCheck,
  ShieldWarning,
  MapPin,
  Plus,
  Trash,
  Gear,
  ToggleLeft,
  ToggleRight,
  ChartLine,
  Clock,
  MagnifyingGlass,
  ArrowCounterClockwise,
  X,
  CheckCircle,
  XCircle,
  Info,
  Warning,
  Minus,
  ArrowUp,
  ArrowDown,
  Funnel,
  CaretLeft,
  CaretRight,
} from '@phosphor-icons/react';

// Country center coordinates for map markers
const COUNTRY_COORDS = {
  US: { lat: 39.8283, lng: -98.5795 },
  GB: { lat: 55.3781, lng: -3.4360 },
  CA: { lat: 56.1304, lng: -106.3468 },
  AU: { lat: -25.2744, lng: 133.7751 },
  DE: { lat: 51.1657, lng: 10.4515 },
  FR: { lat: 46.2276, lng: 2.2137 },
  JP: { lat: 36.2048, lng: 138.2529 },
  IT: { lat: 41.8719, lng: 12.5674 },
  ES: { lat: 40.4637, lng: -3.7492 },
  NL: { lat: 52.1326, lng: 5.2913 },
  CN: { lat: 35.8617, lng: 104.1954 },
  IN: { lat: 20.5937, lng: 78.9629 },
  BR: { lat: -14.2350, lng: -51.9253 },
  RU: { lat: 61.5240, lng: 105.3188 },
  KR: { lat: 35.9078, lng: 127.7669 },
  MX: { lat: 23.6345, lng: -102.5528 },
  ZA: { lat: -30.5595, lng: 22.9375 },
  NG: { lat: 9.0820, lng: 8.6753 },
  EG: { lat: 26.8206, lng: 30.8025 },
  AU: { lat: -25.2744, lng: 133.7751 },
  NZ: { lat: -40.9006, lng: 174.8860 },
  SE: { lat: 60.1282, lng: 18.6435 },
  NO: { lat: 60.4720, lng: 8.4689 },
  CH: { lat: 46.8182, lng: 8.2275 },
};

// Country code to name mapping
const COUNTRY_NAMES = {
  US: 'United States', GB: 'United Kingdom', CA: 'Canada', AU: 'Australia',
  DE: 'Germany', FR: 'France', JP: 'Japan', IT: 'Italy', ES: 'Spain',
  NL: 'Netherlands', BE: 'Belgium', SE: 'Sweden', NO: 'Norway', CH: 'Switzerland',
  AT: 'Austria', IE: 'Ireland', PL: 'Poland', PT: 'Portugal', DK: 'Denmark',
  FI: 'Finland', GR: 'Greece', CZ: 'Czech Republic', HU: 'Hungary', RO: 'Romania',
  SK: 'Slovakia', BG: 'Bulgaria', HR: 'Croatia', SI: 'Slovenia', EE: 'Estonia',
  LV: 'Latvia', LT: 'Lithuania', CY: 'Cyprus', MT: 'Malta', LU: 'Luxembourg',
  NZ: 'New Zealand', CN: 'China', IN: 'India', BR: 'Brazil', MX: 'Mexico',
  RU: 'Russia', KR: 'South Korea', SG: 'Singapore', HK: 'Hong Kong', TW: 'Taiwan',
  ZA: 'South Africa', AE: 'United Arab Emirates', SA: 'Saudi Arabia', TR: 'Turkey',
  IL: 'Israel', NG: 'Nigeria', EG: 'Egypt', AR: 'Argentina', CL: 'Chile',
  CO: 'Colombia', PE: 'Peru', VE: 'Venezuela', UA: 'Ukraine', BY: 'Belarus',
  KZ: 'Kazakhstan', TH: 'Thailand', VN: 'Vietnam', ID: 'Indonesia', MY: 'Malaysia',
  PH: 'Philippines', PK: 'Pakistan', BD: 'Bangladesh',
};

// Color palette for traffic heat map
const HEAT_COLORS = {
  0: '#1e293b',    // 0 visits
  1: '#0f172a',    // Low
  2: '#1e3a5f',    // Low-Medium
  3: '#16537e',    // Medium
  4: '#0d6e9e',    // Medium-High
  5: '#0a86b8',    // High
  6: '#059669',    // Very High
  7: '#10b981',    // Ultra High
  8: '#22c55e',    // Max Traffic
};

function getHeatColor(visits, maxVisits) {
  if (visits === 0 || maxVisits === 0) return HEAT_COLORS[0];
  const ratio = visits / maxVisits;
  if (ratio < 0.1) return HEAT_COLORS[1];
  if (ratio < 0.25) return HEAT_COLORS[2];
  if (ratio < 0.4) return HEAT_COLORS[3];
  if (ratio < 0.55) return HEAT_COLORS[4];
  if (ratio < 0.7) return HEAT_COLORS[5];
  if (ratio < 0.85) return HEAT_COLORS[6];
  if (ratio < 0.95) return HEAT_COLORS[7];
  return HEAT_COLORS[8];
}

// Simple World Map Component (SVG-based)
function WorldMap({ data, blockedCountries, onCountryClick, zoom, setZoom }) {
  const { t } = useTranslation();
  
  // Country path data (simplified world map)
  const countryPaths = {
    US: "M 50 80 L 150 80 L 150 130 L 50 130 Z",
    CA: "M 50 40 L 150 40 L 150 75 L 50 75 Z",
    MX: "M 80 130 L 130 130 L 130 160 L 80 160 Z",
    BR: "M 180 170 L 240 170 L 240 220 L 180 220 Z",
    AR: "M 180 220 L 210 220 L 210 260 L 180 260 Z",
    GB: "M 290 60 L 310 60 L 310 80 L 290 80 Z",
    FR: "M 290 90 L 320 90 L 320 110 L 290 110 Z",
    DE: "M 320 70 L 350 70 L 350 90 L 320 90 Z",
    ES: "M 270 100 L 300 100 L 300 120 L 270 120 Z",
    IT: "M 330 100 L 350 100 L 350 130 L 330 130 Z",
    PT: "M 260 105 L 275 105 L 275 115 L 260 115 Z",
    NL: "M 310 60 L 325 60 L 325 70 L 310 70 Z",
    BE: "M 305 75 L 315 75 L 315 85 L 305 85 Z",
    SE: "M 330 40 L 360 40 L 360 70 L 330 70 Z",
    NO: "M 320 30 L 350 30 L 350 50 L 320 50 Z",
    FI: "M 370 30 L 410 30 L 410 50 L 370 50 Z",
    PL: "M 350 70 L 380 70 L 380 90 L 350 90 Z",
    RU: "M 380 30 L 550 30 L 550 90 L 380 90 Z",
    UA: "M 370 80 L 400 80 L 400 100 L 370 100 Z",
    CN: "M 480 90 L 550 90 L 550 140 L 480 140 Z",
    JP: "M 560 100 L 580 100 L 580 140 L 560 140 Z",
    KR: "M 540 110 L 555 110 L 555 130 L 540 130 Z",
    TW: "M 535 130 L 545 130 L 545 150 L 535 150 Z",
    IN: "M 450 120 L 500 120 L 500 170 L 450 170 Z",
    PK: "M 430 110 L 460 110 L 460 130 L 430 130 Z",
    BD: "M 480 130 L 495 130 L 495 150 L 480 150 Z",
    TH: "M 500 130 L 520 130 L 520 160 L 500 160 Z",
    VN: "M 520 130 L 540 130 L 540 170 L 520 170 Z",
    PH: "M 540 140 L 560 140 L 560 170 L 540 170 Z",
    ID: "M 510 180 L 570 180 L 570 220 L 510 220 Z",
    MY: "M 500 160 L 520 160 L 520 180 L 500 180 Z",
    SG: "M 505 165 L 515 165 L 515 175 L 505 175 Z",
    AU: "M 530 220 L 600 220 L 600 280 L 530 280 Z",
    NZ: "M 610 260 L 640 260 L 640 290 L 610 290 Z",
    ZA: "M 320 230 L 380 230 L 380 270 L 320 270 Z",
    NG: "M 290 170 L 320 170 L 320 200 L 290 200 Z",
    EG: "M 350 150 L 380 150 L 380 180 L 350 180 Z",
    SA: "M 360 150 L 400 150 L 400 180 L 360 180 Z",
    AE: "M 390 160 L 410 160 L 410 170 L 390 170 Z",
    TR: "M 350 100 L 400 100 L 400 120 L 350 120 Z",
    IL: "M 365 145 L 375 145 L 375 155 L 365 155 Z",
  };

  // Create stats map
  const statsMap = {};
  if (data?.countries) {
    data.countries.forEach(c => {
      statsMap[c.country_code] = c;
    });
  }

  const blockedSet = new Set(blockedCountries || []);

  // Calculate max visits for heat coloring
  const maxVisits = data?.countries ? Math.max(...data.countries.map(c => c.total_visits), 1) : 1;

  return (
    <div 
      className="relative w-full h-64 lg:h-96 bg-slate-900 rounded-xl overflow-hidden"
      style={{ 
        backgroundImage: `radial-gradient(circle at 50% 50%, #0f172a 0%, #020617 100%)`,
      }}
    >
      {/* Zoom controls */}
      <div className="absolute top-3 right-3 z-10 flex flex-col gap-1">
        <button
          onClick={() => setZoom(Math.min(zoom + 0.2, 2))}
          className="w-8 h-8 bg-slate-800/80 hover:bg-slate-700 rounded-lg flex items-center justify-center text-white transition-colors"
        >
          <ArrowUp size={16} />
        </button>
        <button
          onClick={() => setZoom(Math.max(zoom - 0.2, 0.5))}
          className="w-8 h-8 bg-slate-800/80 hover:bg-slate-700 rounded-lg flex items-center justify-center text-white transition-colors"
        >
          <ArrowDown size={16} />
        </button>
      </div>

      {/* Map SVG */}
      <svg
        viewBox="0 0 680 320"
        className="w-full h-full transition-transform duration-300"
        style={{ transform: `scale(${zoom})`, transformOrigin: 'center' }}
      >
        {/* Background grid */}
        <defs>
          <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
            <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e293b" strokeWidth="0.5" />
          </pattern>
        </defs>
        <rect width="680" height="320" fill="url(#grid)" />

        {/* Country markers */}
        {Object.entries(COUNTRY_COORDS).map(([code, coords]) => {
          const country = statsMap[code];
          const isBlocked = blockedSet.has(code);
          const visits = country?.total_visits || 0;
          const color = getHeatColor(visits, maxVisits);
          
          // Convert lat/lng to x/y (simplified projection)
          const x = ((coords.lng + 180) / 360) * 680;
          const y = ((90 - coords.lat) / 180) * 320;
          
          const radius = Math.max(4, Math.min(20, Math.sqrt(visits + 1) * 3));
          
          return (
            <g
              key={code}
              onClick={() => onCountryClick?.(code)}
              className="cursor-pointer transition-all duration-200 hover:opacity-80"
            >
              {/* Heat circle */}
              <circle
                cx={x}
                cy={y}
                r={radius}
                fill={color}
                fillOpacity={0.7}
                stroke={isBlocked ? '#ef4444' : color}
                strokeWidth={isBlocked ? 2 : 1}
              />
              
              {/* Country label for high traffic */}
              {visits > 0 && radius > 6 && (
                <text
                  x={x}
                  y={y - radius - 5}
                  textAnchor="middle"
                  fill="#94a3b8"
                  fontSize="8"
                  fontFamily="sans-serif"
                >
                  {code}
                </text>
              )}
              
              {/* Blocked indicator */}
              {isBlocked && (
                <text
                  x={x}
                  y={y}
                  textAnchor="middle"
                  fill="#fff"
                  fontSize="12"
                  fontFamily="sans-serif"
                >
                  🚫
                </text>
              )}
            </g>
          );
        })}
      </svg>

      {/* Legend */}
      <div className="absolute bottom-3 left-3 bg-slate-800/90 rounded-lg p-2 text-xs">
        <p className="text-slate-400 mb-1">{t('admin.geo.traffic')}</p>
        <div className="flex gap-1">
          {Object.entries(HEAT_COLORS).slice(0, 5).map(([level, color]) => (
            <div key={level} className="w-4 h-4 rounded-sm" style={{ backgroundColor: color }} />
          ))}
        </div>
      </div>
    </div>
  );
}

// Settings Panel
function SettingsPanel({ settings, onUpdate }) {
  const { t } = useTranslation();
  const [localSettings, setLocalSettings] = useState(settings);

  useEffect(() => {
    setLocalSettings(settings);
  }, [settings]);

  const handleToggle = async (key) => {
    const newValue = !localSettings[key];
    setLocalSettings(prev => ({ ...prev, [key]: newValue }));
    try {
      await onUpdate({ [key]: newValue });
    } catch (e) {
      setLocalSettings(prev => ({ ...prev, [key]: !newValue }));
    }
  };

  return (
    <div className="bg-slate-800/50 rounded-xl p-4 space-y-4">
      <h4 className="text-white font-medium flex items-center gap-2">
        <Gear size={18} />
        {t('admin.geo.settings')}
      </h4>

      <div className="space-y-3">
        {/* Enable Toggle */}
        <div className="flex items-center justify-between">
          <span className="text-slate-300 text-sm">{t('admin.geo.enableProtection')}</span>
          <button
            onClick={() => handleToggle('enabled')}
            className={`p-1 rounded transition-colors ${
              localSettings?.enabled ? 'text-green-400' : 'text-slate-500'
            }`}
          >
            {localSettings?.enabled ? <ToggleRight size={28} /> : <ToggleLeft size={28} />}
          </button>
        </div>

        {/* Block Mode */}
        <div className="flex items-center justify-between">
          <span className="text-slate-300 text-sm">{t('admin.geo.blockMode')}</span>
          <select
            value={localSettings?.block_mode || 'blacklist'}
            onChange={async (e) => {
              const value = e.target.value;
              setLocalSettings(prev => ({ ...prev, block_mode: value }));
              try {
                await onUpdate({ block_mode: value });
              } catch (e) {
                setLocalSettings(prev => ({ ...prev, block_mode: localSettings?.block_mode }));
              }
            }}
            className="bg-slate-700 text-white text-sm px-2 py-1 rounded border border-white/10"
          >
            <option value="blacklist">{t('admin.geo.blacklist')}</option>
            <option value="whitelist">{t('admin.geo.whitelist')}</option>
          </select>
        </div>

        {/* Notification Toggle */}
        <div className="flex items-center justify-between">
          <span className="text-slate-300 text-sm">{t('admin.geo.notifications')}</span>
          <button
            onClick={() => handleToggle('enable_notifications')}
            className={`p-1 rounded transition-colors ${
              localSettings?.enable_notifications ? 'text-green-400' : 'text-slate-500'
            }`}
          >
            {localSettings?.enable_notifications ? <ToggleRight size={28} /> : <ToggleLeft size={28} />}
          </button>
        </div>

        {/* Logging Toggles */}
        <div className="flex items-center justify-between">
          <span className="text-slate-300 text-sm">{t('admin.geo.logBlocked')}</span>
          <button
            onClick={() => handleToggle('log_blocked_attempts')}
            className={`p-1 rounded transition-colors ${
              localSettings?.log_blocked_attempts ? 'text-green-400' : 'text-slate-500'
            }`}
          >
            {localSettings?.log_blocked_attempts ? <ToggleRight size={28} /> : <ToggleLeft size={28} />}
          </button>
        </div>
      </div>
    </div>
  );
}

// Rules List
function RulesList({ rules, onDelete, onToggle }) {
  const { t } = useTranslation();

  return (
    <div className="bg-slate-800/50 rounded-xl overflow-hidden">
      <div className="p-4 border-b border-white/10">
        <h4 className="text-white font-medium flex items-center gap-2">
          <ShieldWarning size={18} className="text-red-400" />
          {t('admin.geo.blockingRules')}
        </h4>
      </div>

      <div className="max-h-64 overflow-y-auto">
        {rules?.length === 0 ? (
          <div className="p-4 text-center text-slate-500 text-sm">
            {t('admin.geo.noRules')}
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-slate-800/30">
              <tr className="text-left text-xs text-slate-400">
                <th className="p-2">{t('admin.geo.type')}</th>
                <th className="p-2">{t('admin.geo.value')}</th>
                <th className="p-2">{t('admin.geo.action')}</th>
                <th className="p-2"></th>
              </tr>
            </thead>
            <tbody>
              {rules?.map((rule) => (
                <tr key={rule.id} className="border-t border-white/5">
                  <td className="p-2 text-slate-300 text-sm">{rule.type}</td>
                  <td className="p-2 text-slate-300 text-sm">
                    {rule.country_name || COUNTRY_NAMES[rule.value] || rule.value}
                  </td>
                  <td className="p-2">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                      rule.action === 'allow' 
                        ? 'bg-green-500/20 text-green-400' 
                        : 'bg-red-500/20 text-red-400'
                    }`}>
                      {rule.action}
                    </span>
                  </td>
                  <td className="p-2">
                    <button
                      onClick={() => onDelete(rule.id)}
                      className="p-1 hover:bg-red-500/20 rounded text-slate-400 hover:text-red-400 transition-colors"
                    >
                      <Trash size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

// Add Rule Dialog
function AddRuleDialog({ isOpen, onClose, onAdd }) {
  const { t } = useTranslation();
  const [ruleType, setRuleType] = useState('country');
  const [value, setValue] = useState('');
  const [action, setAction] = useState('block');
  const [loading, setLoading] = useState(false);

  const handleAdd = async () => {
    if (!value) return;
    setLoading(true);
    try {
      await onAdd({ rule_type: ruleType, value, action });
      onClose();
      setValue('');
    } catch (e) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-slate-800 rounded-xl p-6 w-full max-w-md border border-white/10">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-white font-medium">{t('admin.geo.addRule')}</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X size={20} />
          </button>
        </div>

        <div className="space-y-4">
          <div>
            <label className="text-slate-400 text-sm">{t('admin.geo.type')}</label>
            <select
              value={ruleType}
              onChange={(e) => setRuleType(e.target.value)}
              className="w-full bg-slate-700 text-white px-3 py-2 rounded-lg mt-1"
            >
              <option value="country">{t('admin.geo.country')}</option>
              <option value="ip_range">{t('admin.geo.cidr')}</option>
              <option value="ip_single">{t('admin.geo.ipAddress')}</option>
            </select>
          </div>

          <div>
            <label className="text-slate-400 text-sm">
              {ruleType === 'country' ? t('admin.geo.countryCode') : 
               ruleType === 'ip_range' ? t('admin.geo.cidrRange') : t('admin.geo.ipAddress')}
            </label>
            {ruleType === 'country' ? (
              <select
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className="w-full bg-slate-700 text-white px-3 py-2 rounded-lg mt-1"
              >
                <option value="">{t('admin.geo.selectCountry')}</option>
                {Object.entries(COUNTRY_NAMES).map(([code, name]) => (
                  <option key={code} value={code}>{code} - {name}</option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                placeholder={ruleType === 'ip_range' ? '192.168.0.0/24' : '1.2.3.4'}
                className="w-full bg-slate-700 text-white px-3 py-2 rounded-lg mt-1"
              />
            )}
          </div>

          <div>
            <label className="text-slate-400 text-sm">{t('admin.geo.action')}</label>
            <select
              value={action}
              onChange={(e) => setAction(e.target.value)}
              className="w-full bg-slate-700 text-white px-3 py-2 rounded-lg mt-1"
            >
              <option value="block">{t('admin.geo.block')}</option>
              <option value="allow">{t('admin.geo.allow')}</option>
            </select>
          </div>

          <button
            onClick={handleAdd}
            disabled={loading || !value}
            className="w-full bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-white py-2 rounded-lg transition-colors"
          >
            {loading ? t('common.loading') : t('admin.geo.addRule')}
          </button>
        </div>
      </div>
    </div>
  );
}

// Blocked Logs
function BlockedLogs({ logs }) {
  const { t } = useTranslation();

  return (
    <div className="bg-slate-800/50 rounded-xl overflow-hidden">
      <div className="p-4 border-b border-white/10">
        <h4 className="text-white font-medium flex items-center gap-2">
          <ShieldWarning size={18} className="text-red-400" />
          {t('admin.geo.blockedAttempts')}
        </h4>
      </div>

      <div className="max-h-48 overflow-y-auto">
        {logs?.length === 0 ? (
          <div className="p-4 text-center text-slate-500 text-sm">
            {t('admin.geo.noLogs')}
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-slate-800/30">
              <tr className="text-left text-xs text-slate-400">
                <th className="p-2">IP</th>
                <th className="p-2">Country</th>
                <th className="p-2">Time</th>
                <th className="p-2">Reason</th>
              </tr>
            </thead>
            <tbody>
              {logs?.slice(0, 20).map((log, i) => (
                <tr key={i} className="border-t border-white/5">
                  <td className="p-2 text-slate-300 text-xs font-mono">{log.ip_address}</td>
                  <td className="p-2 text-slate-300 text-xs">{log.country_code}</td>
                  <td className="p-2 text-slate-400 text-xs">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="p-2 text-slate-400 text-xs">{log.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

// Top Countries Stats
function TopCountries({ countries }) {
  const { t } = useTranslation();

  return (
    <div className="bg-slate-800/50 rounded-xl p-4">
      <h4 className="text-white font-medium mb-3 flex items-center gap-2">
        <ChartLine size={18} />
        {t('admin.geo.topCountries')}
      </h4>

      <div className="space-y-2">
        {countries?.slice(0, 5).map((country, i) => (
          <div key={country.country_code} className="flex items-center gap-2">
            <span className="text-slate-500 text-xs w-4">{i + 1}</span>
            <span className="text-white text-sm flex-1">
              {COUNTRY_NAMES[country.country_code] || country.country_code}
            </span>
            <span className="text-slate-400 text-xs">{country.total_visits}</span>
            {country.blocked > 0 && (
              <span className="text-red-400 text-xs">({country.blocked} blocked)</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// Main GeoBlocking Panel
export function GeoBlockingPanel() {
  const { t } = useTranslation();
  const [activeTab, setActiveTab] = useState('map'); // map, rules, logs, settings
  const [settings, setSettings] = useState({});
  const [rules, setRules] = useState([]);
  const [stats, setStats] = useState({});
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddRule, setShowAddRule] = useState(false);
  const [zoom, setZoom] = useState(1);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [settingsRes, rulesRes, statsRes, logsRes] = await Promise.all([
        api.get('/admin/geo-blocking/settings'),
        api.get('/admin/geo-blocking/rules'),
        api.get('/admin/geo-blocking/statistics', { params: { days: 7 } }),
        api.get('/admin/geo-blocking/logs', { params: { blocked_only: true, limit: 50 } }),
      ]);
      
      setSettings(settingsRes.data);
      setRules(rulesRes.data.rules || []);
      setStats(statsRes.data || {});
      setLogs(logsRes.data.logs || []);
    } catch (error) {
      console.error('Failed to fetch geo-blocking data:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleUpdateSettings = async (updates) => {
    await api.put('/admin/geo-blocking/settings', updates);
    fetchData();
  };

  const handleAddRule = async (rule) => {
    await api.post('/admin/geo-blocking/rules', rule);
    toast.success(t('admin.geo.ruleAdded'));
    fetchData();
  };

  const handleDeleteRule = async (ruleId) => {
    await api.delete(`/admin/geo-blocking/rules/${ruleId}`);
    toast.success(t('admin.geo.ruleDeleted'));
    fetchData();
  };

  // Get blocked country codes
  const blockedCountries = rules
    .filter(r => r.type === 'country' && r.action === 'block' && r.enabled)
    .map(r => r.value);

  return (
    <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur-xl border border-white/10 rounded-2xl">
      {/* Header */}
      <div className="p-6 border-b border-white/10">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <Globe className="text-amber-400" />
            {t('admin.geo.title')}
            <span className="text-sm font-normal text-slate-400">
              ({rules.length} {t('admin.geo.rules')})
            </span>
          </h3>
          
          <button
            onClick={() => setShowAddRule(true)}
            className="bg-amber-500 hover:bg-amber-600 text-white px-3 py-1.5 rounded-lg text-sm flex items-center gap-1 transition-colors"
          >
            <Plus size={16} />
            {t('admin.geo.addRule')}
          </button>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 mt-4">
          {[
            { id: 'map', label: t('admin.geo.map'), icon: Globe },
            { id: 'rules', label: t('admin.geo.rules'), icon: ShieldWarning },
            { id: 'logs', label: t('admin.geo.logs'), icon: Clock },
            { id: 'settings', label: t('admin.geo.settings'), icon: Gear },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-sm flex items-center gap-1.5 transition-colors ${
                activeTab === tab.id
                  ? 'bg-amber-500/20 text-amber-400'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <tab.icon size={16} />
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="p-6">
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="w-8 h-8 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : (
          <>
            {/* Map Tab */}
            {activeTab === 'map' && (
              <div className="space-y-4">
                <WorldMap 
                  data={stats} 
                  blockedCountries={blockedCountries}
                  zoom={zoom}
                  setZoom={setZoom}
                />
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <TopCountries countries={stats.countries} />
                  <SettingsPanel settings={settings} onUpdate={handleUpdateSettings} />
                </div>
              </div>
            )}

            {/* Rules Tab */}
            {activeTab === 'rules' && (
              <div className="space-y-4">
                <RulesList rules={rules} onDelete={handleDeleteRule} />
              </div>
            )}

            {/* Logs Tab */}
            {activeTab === 'logs' && (
              <BlockedLogs logs={logs} />
            )}

            {/* Settings Tab */}
            {activeTab === 'settings' && (
              <SettingsPanel settings={settings} onUpdate={handleUpdateSettings} />
            )}
          </>
        )}
      </div>

      {/* Add Rule Dialog */}
      <AddRuleDialog
        isOpen={showAddRule}
        onClose={() => setShowAddRule(false)}
        onAdd={handleAddRule}
      />
    </div>
  );
}