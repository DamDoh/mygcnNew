import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Switch } from '../ui/switch';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  CreditCard,
  Envelope,
  Brain,
  Sparkle,
  Key,
  CheckCircle,
  XCircle,
  ArrowSquareOut,
  Eye,
  EyeSlash,
  FloppyDisk,
  Trash,
  Lightning,
  Info,
  ShieldCheck,
  Warning
} from '@phosphor-icons/react';

// Icon mapping for services
const SERVICE_ICONS = {
  'credit-card': CreditCard,
  'envelope': Envelope,
  'brain': Brain,
  'sparkle': Sparkle,
  'key': Key
};

function ServiceCard({ 
  serviceId, 
  config, 
  onEdit, 
  onTest, 
  onToggle,
  testing 
}) {
  const Icon = SERVICE_ICONS[config.icon] || Key;
  const isConfigured = config.configured;
  const isEnabled = config.enabled;
  
  return (
    <div 
      className={`relative bg-gradient-to-br from-slate-800/60 to-slate-900/60 backdrop-blur-xl border rounded-2xl p-6 transition-all hover:border-amber-500/30 ${
        isConfigured && isEnabled 
          ? 'border-emerald-500/30' 
          : isConfigured 
            ? 'border-amber-500/20'
            : 'border-white/10'
      }`}
    >
      {/* Status indicator */}
      <div className="absolute top-4 right-4">
        {isConfigured ? (
          isEnabled ? (
            <span className="flex items-center gap-1.5 text-xs text-emerald-400 bg-emerald-500/10 px-2 py-1 rounded-full">
              <CheckCircle size={14} weight="fill" />
              Active
            </span>
          ) : (
            <span className="flex items-center gap-1.5 text-xs text-amber-400 bg-amber-500/10 px-2 py-1 rounded-full">
              <Warning size={14} weight="fill" />
              Disabled
            </span>
          )
        ) : (
          <span className="flex items-center gap-1.5 text-xs text-slate-400 bg-slate-500/10 px-2 py-1 rounded-full">
            <XCircle size={14} />
            Not Configured
          </span>
        )}
      </div>

      {/* Service info */}
      <div className="flex items-start gap-4">
        <div className={`p-3 rounded-xl ${
          isConfigured && isEnabled 
            ? 'bg-emerald-500/20 border border-emerald-500/30' 
            : 'bg-slate-700/50 border border-white/10'
        }`}>
          <Icon 
            size={28} 
            className={isConfigured && isEnabled ? 'text-emerald-400' : 'text-slate-400'} 
            weight="duotone" 
          />
        </div>
        <div className="flex-1 pr-20">
          <h3 className="text-lg font-semibold text-white">{config.name}</h3>
          <p className="text-sm text-slate-400 mt-1">{config.description}</p>
        </div>
      </div>

      {/* API Key display */}
      {isConfigured && (
        <div className="mt-4 p-3 bg-slate-900/50 rounded-lg border border-white/5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-500 mb-1">API Key</p>
              <p className="text-sm font-mono text-slate-300">{config.masked_key}</p>
            </div>
            <div className="flex items-center gap-2">
              {config.source === 'database' && (
                <span className="text-xs text-blue-400 bg-blue-500/10 px-2 py-0.5 rounded">
                  Dashboard
                </span>
              )}
              {config.source === 'environment' && (
                <span className="text-xs text-purple-400 bg-purple-500/10 px-2 py-0.5 rounded">
                  Environment
                </span>
              )}
            </div>
          </div>
          {config.last_updated && (
            <p className="text-xs text-slate-500 mt-2">
              Last updated: {new Date(config.last_updated).toLocaleDateString()}
            </p>
          )}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-3 mt-4">
        <Button
          variant="outline"
          size="sm"
          onClick={() => onEdit(serviceId, config)}
          className="flex-1 border-white/10 hover:bg-white/5"
        >
          <Key size={16} className="mr-2" />
          {isConfigured ? 'Update Key' : 'Configure'}
        </Button>
        
        {isConfigured && (
          <>
            <Button
              variant="outline"
              size="sm"
              onClick={() => onTest(serviceId)}
              disabled={testing === serviceId}
              className="border-white/10 hover:bg-white/5"
            >
              {testing === serviceId ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-amber-400/30 border-t-amber-400 rounded-full animate-spin" />
                  Testing
                </span>
              ) : (
                <>
                  <Lightning size={16} className="mr-2" />
                  Test
                </>
              )}
            </Button>
            
            <Switch
              checked={isEnabled}
              onCheckedChange={(checked) => onToggle(serviceId, checked)}
              className="data-[state=checked]:bg-emerald-500"
            />
          </>
        )}
        
        <a
          href={config.docs_url}
          target="_blank"
          rel="noopener noreferrer"
          className="p-2 text-slate-400 hover:text-white transition-colors"
          title={t('apiSettings.viewDocs')}
        >
          <ArrowSquareOut size={18} />
        </a>
      </div>
    </div>
  );
}

export function APISettingsPanel() {
  const { t } = useTranslation();
  const [configs, setConfigs] = useState({});
  const [loading, setLoading] = useState(true);
  const [editingService, setEditingService] = useState(null);
  const [showApiKey, setShowApiKey] = useState(false);
  const [testing, setTesting] = useState(null);
  const [formData, setFormData] = useState({
    api_key: '',
    sender_email: ''
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchConfigs();
  }, []);

  const fetchConfigs = async () => {
    try {
      const response = await api.get('/admin/config/status');
      setConfigs(response.data.configs);
    } catch (error) {
      toast.error(t('toast.failed_to_load_api_configurations'));
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (serviceId, config) => {
    setEditingService({ id: serviceId, ...config });
    setFormData({
      api_key: '',
      sender_email: config.additional_config?.sender_email || ''
    });
    setShowApiKey(false);
  };

  const handleSave = async () => {
    if (!editingService) return;
    
    setSaving(true);
    try {
      const payload = {};
      
      if (formData.api_key) {
        payload.api_key = formData.api_key;
      }
      
      // Handle additional config
      if (editingService.additional_fields?.includes('sender_email')) {
        payload.additional_config = {
          sender_email: formData.sender_email
        };
      }
      
      await api.put(`/admin/config/${editingService.id}`, payload);
      toast.success(`${editingService.name} configuration updated`);
      setEditingService(null);
      fetchConfigs();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_save_configuration'));
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async (serviceId) => {
    setTesting(serviceId);
    try {
      const response = await api.post(`/admin/config/${serviceId}/test`);
      if (response.data.success) {
        toast.success(response.data.message || t('toast.connection_successful'));
      } else {
        toast.error(response.data.error || t('toast.connection_test_failed'));
      }
    } catch (error) {
      toast.error(t('toast.connection_test_failed'));
    } finally {
      setTesting(null);
    }
  };

  const handleToggle = async (serviceId, enabled) => {
    try {
      await api.put(`/admin/config/${serviceId}`, { enabled });
      toast.success(`${configs[serviceId]?.name} ${enabled ? t('toast.enabled') : t('toast.disabled')}`);
      fetchConfigs();
    } catch (error) {
      toast.error(t('toast.failed_to_update_status'));
    }
  };

  const handleDelete = async () => {
    if (!editingService) return;
    
    try {
      await api.delete(`/admin/config/${editingService.id}`);
      toast.success(`${editingService.name} configuration removed`);
      setEditingService(null);
      fetchConfigs();
    } catch (error) {
      toast.error(t('toast.failed_to_delete_configuration'));
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="w-8 h-8 border-2 border-amber-400/30 border-t-amber-400 rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldCheck className="text-amber-400" size={24} weight="duotone" />
            API Configuration
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Manage third-party service integrations securely
          </p>
        </div>
      </div>

      {/* Info banner */}
      <div className="bg-blue-500/10 border border-blue-500/20 rounded-xl p-4 flex items-start gap-3">
        <Info size={20} className="text-blue-400 mt-0.5 flex-shrink-0" />
        <div className="text-sm">
          <p className="text-blue-300 font-medium">Secure Storage</p>
          <p className="text-blue-400/80 mt-1">
            API keys are encrypted before storage and never exposed in logs or responses. 
            Dashboard configurations take priority over environment variables.
          </p>
        </div>
      </div>

      {/* Service cards */}
      <div className="grid gap-4">
        {Object.entries(configs).map(([serviceId, config]) => (
          <ServiceCard
            key={serviceId}
            serviceId={serviceId}
            config={config}
            onEdit={handleEdit}
            onTest={handleTest}
            onToggle={handleToggle}
            testing={testing}
          />
        ))}
      </div>

      {/* Edit Dialog */}
      <Dialog open={!!editingService} onOpenChange={() => setEditingService(null)}>
        <DialogContent className="bg-slate-900 border-white/10 text-white max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              {editingService && SERVICE_ICONS[editingService.icon] && 
                React.createElement(SERVICE_ICONS[editingService.icon], { 
                  size: 24, 
                  className: "text-amber-400",
                  weight: "duotone"
                })
              }
              Configure {editingService?.name}
            </DialogTitle>
            <DialogDescription className="text-slate-400">
              Enter your API key to enable this integration.
              {editingService?.docs_url && (
                <a 
                  href={editingService.docs_url} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="text-amber-400 hover:text-amber-300 ml-1 inline-flex items-center gap-1"
                >
                  Get your API key <ArrowSquareOut size={14} />
                </a>
              )}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            {/* API Key input */}
            <div className="space-y-2">
              <Label htmlFor="api_key" className="text-slate-300">API Key</Label>
              <div className="relative">
                <Input
                  id="api_key"
                  type={showApiKey ? "text" : "password"}
                  value={formData.api_key}
                  onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                  placeholder={editingService?.configured ? "Enter new key to update" : "Enter your API key"}
                  className="bg-slate-800 border-white/10 text-white pr-10 font-mono"
                />
                <button
                  type="button"
                  onClick={() => setShowApiKey(!showApiKey)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showApiKey ? <EyeSlash size={18} /> : <Eye size={18} />}
                </button>
              </div>
              {editingService?.configured && (
                <p className="text-xs text-slate-500">
                  Current: {editingService.masked_key}
                </p>
              )}
            </div>

            {/* Additional fields for specific services */}
            {editingService?.additional_fields?.includes('sender_email') && (
              <div className="space-y-2">
                <Label htmlFor="sender_email" className="text-slate-300">Sender Email</Label>
                <Input
                  id="sender_email"
                  type="email"
                  value={formData.sender_email}
                  onChange={(e) => setFormData({ ...formData, sender_email: e.target.value })}
                  placeholder={t('apiSettings.senderEmailPlaceholder')}
                  className="bg-slate-800 border-white/10 text-white"
                />
                <p className="text-xs text-slate-500">
                  Email address used as the sender for notifications
                </p>
              </div>
            )}
          </div>

          <DialogFooter className="flex gap-2">
            {editingService?.configured && editingService?.source === 'database' && (
              <Button
                variant="destructive"
                onClick={handleDelete}
                className="mr-auto"
              >
                <Trash size={16} className="mr-2" />
                Remove
              </Button>
            )}
            <Button
              variant="outline"
              onClick={() => setEditingService(null)}
              className="border-white/10"
            >
              Cancel
            </Button>
            <Button
              onClick={handleSave}
              disabled={saving || !formData.api_key}
              className="bg-amber-500 hover:bg-amber-600 text-slate-900"
            >
              {saving ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-slate-900/30 border-t-slate-900 rounded-full animate-spin" />
                  Saving
                </span>
              ) : (
                <>
                  <FloppyDisk size={16} className="mr-2" />
                  Save
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default APISettingsPanel;
