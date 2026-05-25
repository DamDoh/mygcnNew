import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import {
  Gear,
  Plus,
  Trash,
  PencilSimple,
  CheckCircle,
  XCircle,
  ArrowClockwise,
  FloppyDisk,
  Warning,
  Info,
  ToggleLeft,
  ToggleRight
} from '@phosphor-icons/react';

// Settings categories
const SETTINGS_CATEGORIES = {
  general: {
    label: 'General Settings',
    icon: Gear,
    settings: [
      { key: 'site_name', label: 'Site Name', type: 'text', description: 'Platform display name' },
      { key: 'site_description', label: 'Site Description', type: 'textarea', description: 'Short description of the platform' },
      { key: 'support_email', label: 'Support Email', type: 'email', description: 'Contact email for support' },
      { key: 'timezone', label: 'Timezone', type: 'select', options: [
        { value: 'UTC', label: 'UTC' },
        { value: 'America/New_York', label: 'Eastern Time' },
        { value: 'America/Los_Angeles', label: 'Pacific Time' },
        { value: 'Europe/London', label: 'London' },
        { value: 'Europe/Paris', label: 'Paris' },
        { value: 'Asia/Tokyo', label: 'Tokyo' },
      ]},
      { key: 'language', label: 'Default Language', type: 'select', options: [
        { value: 'en', label: 'English' },
        { value: 'es', label: 'Spanish' },
        { value: 'fr', label: 'French' },
        { value: 'de', label: 'German' },
      ]},
    ]
  },
  security: {
    label: 'Security Settings',
    icon: Shield,
    settings: [
      { key: '2fa_required', label: 'Require 2FA', type: 'toggle', description: 'Require two-factor authentication for all admins' },
      { key: 'session_timeout', label: 'Session Timeout (minutes)', type: 'number', description: 'Auto logout after inactivity' },
      { key: 'password_min_length', label: 'Min Password Length', type: 'number', description: 'Minimum password character count' },
      { key: 'max_login_attempts', label: 'Max Login Attempts', type: 'number', description: 'Lock account after failed attempts' },
      { key: 'ip_whitelist_enabled', label: 'IP Whitelist', type: 'toggle', description: 'Restrict admin access to specific IPs' },
    ]
  },
  moderation: {
    label: 'Moderation Settings',
    icon: ShieldCheck,
    settings: [
      { key: 'auto_moderation', label: 'Auto-Moderation', type: 'toggle', description: 'Automatically flag suspicious content' },
      { key: 'content_review_required', label: 'Content Review', type: 'toggle', description: 'Require approval before publishing' },
      { key: 'report_response_time', label: 'Report Response Time (hours)', type: 'number', description: 'SLA for moderation responses' },
      { key: 'spam_filter_strength', label: 'Spam Filter', type: 'select', options: [
        { value: 'disabled', label: 'Disabled' },
        { value: 'low', label: 'Low' },
        { value: 'medium', label: 'Medium' },
        { value: 'high', label: 'High' },
      ]},
    ]
  },
  email: {
    label: 'Email Settings',
    icon: Envelope,
    settings: [
      { key: 'email_notifications', label: 'Email Notifications', type: 'toggle', description: 'Send email notifications for admin actions' },
      { key: 'email_from_name', label: 'From Name', type: 'text', description: 'Sender name for emails' },
      { key: 'email_from_address', label: 'From Address', type: 'email', description: 'Sender email address' },
    ]
  },
  limits: {
    label: 'Platform Limits',
    icon: ChartBar,
    settings: [
      { key: 'max_users', label: 'Max Users', type: 'number', description: 'Maximum number of users (0 = unlimited)' },
      { key: 'max_storage_mb', label: 'Storage Limit (MB)', type: 'number', description: 'Max storage per user' },
      { key: 'rate_limit_posts', label: 'Post Rate Limit', type: 'number', description: 'Max posts per hour per user' },
      { key: 'rate_limit_api', label: 'API Rate Limit', type: 'number', description: 'Max API requests per minute' },
    ]
  }
};

// Import additional icons
import { Shield, ShieldCheck, Envelope, ChartBar } from '@phosphor-icons/react';

// Setting row component
function SettingRow({ setting, value, onChange }) {
  const { t } = useTranslation();
  
  const renderInput = () => {
    switch (setting.type) {
      case 'text':
      case 'email':
        return (
          <Input
            type={setting.type}
            value={value || ''}
            onChange={(e) => onChange(setting.key, e.target.value)}
            className="bg-slate-800/50 border-slate-700 text-white"
          />
        );
        
      case 'textarea':
        return (
          <Textarea
            value={value || ''}
            onChange={(e) => onChange(setting.key, e.target.value)}
            rows={3}
            className="bg-slate-800/50 border-slate-700 text-white"
          />
        );
        
      case 'number':
        return (
          <Input
            type="number"
            value={value || ''}
            onChange={(e) => onChange(setting.key, e.target.value)}
            className="bg-slate-800/50 border-slate-700 text-white"
          />
        );
        
      case 'toggle':
        return (
          <button
            onClick={() => onChange(setting.key, value === 'true' ? 'false' : 'true')}
            className="flex items-center"
          >
            {value === 'true' ? (
              <ToggleRight size={48} className="text-amber-500" />
            ) : (
              <ToggleLeft size={48} className="text-slate-500" />
            )}
          </button>
        );
        
      case 'select':
        return (
          <Select value={value || ''} onValueChange={(val) => onChange(setting.key, val)}>
            <SelectTrigger className="bg-slate-800/50 border-slate-700">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="bg-slate-800 border-slate-700">
              {setting.options?.map((opt) => (
                <SelectItem key={opt.value} value={opt.value} className="text-slate-300">
                  {opt.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        );
        
      default:
        return (
          <Input
            value={value || ''}
            onChange={(e) => onChange(setting.key, e.target.value)}
            className="bg-slate-800/50 border-slate-700 text-white"
          />
        );
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 bg-slate-800/20 rounded-lg border border-white/5">
      <div>
        <label className="text-white font-medium block">{setting.label}</label>
        <p className="text-slate-500 text-sm mt-1">{setting.description}</p>
      </div>
      <div className="md:col-span-2">
        {renderInput()}
      </div>
    </div>
  );
}

// Main System Config Component
export function SystemConfigPanel() {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [settings, setSettings] = useState({});
  const [originalSettings, setOriginalSettings] = useState({});
  const [activeCategory, setActiveCategory] = useState('general');
  const [hasChanges, setHasChanges] = useState(false);

  const fetchSettings = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/admin/config');
      setSettings(response.data);
      setOriginalSettings(response.data);
    } catch (error) {
      console.error('Failed to fetch settings:', error);
      // Use default mock settings
      setSettings({
        site_name: 'Global Council of Nations',
        site_description: 'A platform for global collaboration and solutions',
        support_email: 'support@gcn.org',
        timezone: 'UTC',
        language: 'en',
        '2fa_required': 'false',
        session_timeout: '30',
        password_min_length: '8',
        max_login_attempts: '5',
        ip_whitelist_enabled: 'false',
        auto_moderation: 'true',
        content_review_required: 'false',
        report_response_time: '24',
        spam_filter_strength: 'medium',
        email_notifications: 'true',
        email_from_name: 'GCN Admin',
        email_from_address: 'admin@gcn.org',
        max_users: '0',
        max_storage_mb: '500',
        rate_limit_posts: '10',
        rate_limit_api: '100'
      });
      setOriginalSettings(settings);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  const handleChange = (key, value) => {
    setSettings(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put('/admin/config', settings);
      toast.success(t('toast.settings_saved_successfully'));
      setOriginalSettings(settings);
      setHasChanges(false);
    } catch (error) {
      console.error('Failed to save settings:', error);
      toast.error(t('toast.failed_to_save_settings'));
    } finally {
      setSaving(false);
    }
  };

  const handleReset = () => {
    setSettings(originalSettings);
    setHasChanges(false);
    toast.info(t('toast.settings_reset_to_saved_values'));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  const currentCategory = SETTINGS_CATEGORIES[activeCategory];
  const categorySettings = currentCategory?.settings || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">System Configuration</h2>
          <p className="text-slate-400 text-sm">Manage platform settings and preferences</p>
        </div>
        
        <div className="flex items-center gap-3">
          {hasChanges && (
            <>
              <Button
                onClick={handleReset}
                variant="outline"
                className="border-slate-700 text-slate-300"
              >
                <ArrowClockwise size={18} className="mr-2" />
                Reset
              </Button>
              <Button
                onClick={handleSave}
                disabled={saving}
                className="bg-amber-500 hover:bg-amber-400 text-slate-900"
              >
                {saving ? (
                  <div className="w-4 h-4 border-2 border-slate-900 border-t-transparent rounded-full animate-spin mr-2" />
                ) : (
                  <FloppyDisk size={18} className="mr-2" />
                )}
                Save Changes
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-white/10 pb-4">
        {Object.entries(SETTINGS_CATEGORIES).map(([key, { label, icon: Icon }]) => (
          <button
            key={key}
            onClick={() => setActiveCategory(key)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              activeCategory === key
                ? 'bg-amber-500 text-slate-900'
                : 'text-slate-400 hover:text-white hover:bg-white/5'
            }`}
          >
            <Icon size={18} />
            {label}
          </button>
        ))}
      </div>

      {/* Settings for active category */}
      <div className="space-y-3">
        {categorySettings.map((setting) => (
          <SettingRow
            key={setting.key}
            setting={setting}
            value={settings[setting.key]}
            onChange={handleChange}
          />
        ))}
      </div>

      {/* Info Box */}
      <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4 flex items-start gap-3">
        <Info size={20} className="text-blue-400 mt-0.5 flex-shrink-0" />
        <div>
          <p className="text-blue-300 font-medium">Configuration Notice</p>
          <p className="text-blue-400/70 text-sm mt-1">
            Some settings may require server restart to take effect. Contact your system administrator for critical changes.
          </p>
        </div>
      </div>
    </div>
  );
}

export default SystemConfigPanel;