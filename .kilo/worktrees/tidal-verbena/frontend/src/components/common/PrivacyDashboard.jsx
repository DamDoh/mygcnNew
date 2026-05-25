import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { privacyAPI } from '../../lib/api';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Switch } from '../ui/switch';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../ui/card';
import { Badge } from '../ui/badge';
import { Progress } from '../ui/progress';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import {
  Shield,
  Lock,
  Eye,
  Bell,
  MapPin,
  Globe,
  Users,
  DeviceMobile as Smartphone,
  Key,
  DeviceMobile,
  Trash,
  Download,
  Warning,
  CheckCircle,
  Clock,
  Gear,
  Pause,
  Play,
  UserMinus,
  UserPlus,
  AppWindow,
  WarningCircle,
  Info,
  LockKey,
  ShieldCheck,
  EyeSlash,
  ChartLine,
  FileText,
  Scissors
} from '@phosphor-icons/react';

/**
 * PrivacyDashboard - Comprehensive privacy settings management
 * Provides granular control over profile visibility, data sharing, 
 * account security, and GDPR/CCPA compliance options.
 */
export const PrivacyDashboard = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeSection, setActiveSection] = useState('overview');
  
  // Privacy state
  const [dashboard, setDashboard] = useState(null);
  const [settings, setSettings] = useState({});
  const [presets, setPresets] = useState([]);
  
  // Blocking/Muting state
  const [blockedUsers, setBlockedUsers] = useState([]);
  const [mutedUsers, setMutedUsers] = useState([]);
  
  // Connected apps
  const [connectedApps, setConnectedApps] = useState([]);
  
  // GDPR/CCPA
  const [compliance, setCompliance] = useState({});
  
  // 2FA state
  const [twoFactor, setTwoFactor] = useState({});
  
  useEffect(() => {
    loadPrivacyData();
  }, []);
  
  const loadPrivacyData = async () => {
    setLoading(true);
    try {
      const [dashboardRes, presetsRes, blockedRes, mutedRes, appsRes, complianceRes, twoFaRes] = await Promise.all([
        privacyAPI.getDashboard().catch(() => ({ data: {} })),
        privacyAPI.getPresetOptions().catch(() => ({ data: { presets: [] } })),
        privacyAPI.getBlockedUsers().catch(() => ({ data: { blocked_users: [] } })),
        privacyAPI.getMutedUsers().catch(() => ({ data: { muted_users: [] } })),
        privacyAPI.getConnectedApps().catch(() => ({ data: { connected_apps: [] } })),
        privacyAPI.getCompliance().catch(() => ({ data: {} })),
        privacyAPI.get2FA().catch(() => ({ data: {} }))
      ]);
      
      setDashboard(dashboardRes.data);
      setPresets(presetsRes.data.presets || []);
      setBlockedUsers(blockedRes.data.blocked_users || []);
      setMutedUsers(mutedRes.data.muted_users || []);
      setConnectedApps(appsRes.data.connected_apps || []);
      setCompliance(complianceRes.data);
      setTwoFactor(twoFaRes.data);
    } catch (error) {
      console.error('Failed to load privacy data:', error);
    }
    setLoading(false);
  };
  
  const updateSetting = async (key, value) => {
    setSaving(true);
    try {
      await privacyAPI.updateSettings({ [key]: value });
      await loadPrivacyData();
      toast.success(t('privacy.settingsSaved'));
    } catch (error) {
      toast.error(t('privacy.settingsError', t('toast.failed_to_save_settings')));
    } finally {
      setSaving(false);
    }
  };
  
  const applyPreset = async (preset) => {
    setSaving(true);
    try {
      await privacyAPI.applyPreset(preset);
      await loadPrivacyData();
      toast.success(t('privacy.presetApplied', `Privacy preset "${preset}" applied`));
    } catch (error) {
      toast.error(t('privacy.presetError'));
    } finally {
      setSaving(false);
    }
  };
  
  const enable2FA = async (method) => {
    try {
      await privacyAPI.enable2FA({ method });
      await loadPrivacyData();
      toast.success(t('privacy.twoFactorEnabled'));
    } catch (error) {
      toast.error(t('privacy.twoFactorError'));
    }
  };
  
  const disable2FA = async () => {
    try {
      await privacyAPI.disable2FA();
      await loadPrivacyData();
      toast.success(t('privacy.twoFactorDisabled'));
    } catch (error) {
      toast.error(t('privacy.twoFactorError'));
    }
  };
  
  const blockUser = async (userId) => {
    try {
      await privacyAPI.blockUser(userId);
      await loadPrivacyData();
      toast.success(t('privacy.userBlocked'));
    } catch (error) {
      toast.error(t('privacy.blockError'));
    }
  };
  
  const unblockUser = async (userId) => {
    try {
      await privacyAPI.unblockUser(userId);
      await loadPrivacyData();
      toast.success(t('privacy.userUnblocked'));
    } catch (error) {
      toast.error(t('privacy.unblockError'));
    }
  };
  
  const muteUser = async (userId) => {
    try {
      await privacyAPI.muteUser(userId);
      await loadPrivacyData();
      toast.success(t('privacy.userMuted'));
    } catch (error) {
      toast.error(t('privacy.muteError'));
    }
  };
  
  const unmuteUser = async (userId) => {
    try {
      await privacyAPI.unmuteUser(userId);
      await loadPrivacyData();
      toast.success(t('privacy.userUnmuted'));
    } catch (error) {
      toast.error(t('privacy.unmuteError'));
    }
  };
  
  const revokeApp = async (appId) => {
    try {
      await privacyAPI.revokeApp(appId);
      await loadPrivacyData();
      toast.success(t('privacy.appRevoked'));
    } catch (error) {
      toast.error(t('privacy.revokeError'));
    }
  };
  
  const requestDataExport = async () => {
    try {
      const result = await privacyAPI.requestDataExport({ export_format: 'json', include_media: true });
      toast.success(t('privacy.exportRequested'));
    } catch (error) {
      toast.error(t('privacy.exportError'));
    }
  };
  
  const requestDataDeletion = async () => {
    if (!confirm(t('privacy.deleteConfirm'))) {
      return;
    }
    try {
      await privacyAPI.requestDataDeletion({ confirmation: true });
      toast.success(t('privacy.deletionRequested'));
    } catch (error) {
      toast.error(t('privacy.deletionError'));
    }
  };
  
  const updateConsent = async (key, value) => {
    try {
      await privacyAPI.updateConsent({ [key]: value });
      await loadPrivacyData();
      toast.success(t('privacy.consentSaved'));
    } catch (error) {
      toast.error(t('privacy.consentError'));
    }
  };
  
  if (loading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="animate-spin w-8 h-8 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full"></div>
      </div>
    );
  }
  
  const sections = [
    { id: 'overview', label: t('privacy.overview'), icon: Shield },
    { id: 'profile', label: t('privacy.profileVisibility'), icon: Eye },
    { id: 'security', label: t('privacy.security'), icon: LockKey },
    { id: 'data', label: t('privacy.dataCollection'), icon: ChartLine },
    { id: 'content', label: t('privacy.content'), icon: Globe },
    { id: 'activity', label: t('privacy.activity'), icon: DeviceMobile },
    { id: 'blocking', label: t('privacy.blocking'), icon: UserMinus },
    { id: 'apps', label: t('privacy.apps'), icon: AppWindow },
    { id: 'compliance', label: t('privacy.compliance'), icon: FileText },
  ];
  
  return (
    <div className="space-y-6">
      {/* Privacy Score Banner */}
      {dashboard && (
        <Card className="bg-gradient-to-r from-[var(--gcn-brand-primary)] to-purple-600 text-white">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5" />
                  {t('privacy.privacyScore')}
                </h3>
                <p className="text-white/80 text-sm mt-1">
                  {dashboard.privacy_score >= 80 
                    ? t('privacy.excellent')
                    : dashboard.privacy_score >= 50 
                      ? t('privacy.good')
                      : t('privacy.needsImprovement')}
                </p>
              </div>
              <div className="text-right">
                <div className="text-4xl font-bold">{dashboard.privacy_score}</div>
                <div className="text-white/80 text-sm">/ 100</div>
              </div>
            </div>
            <Progress value={dashboard.privacy_score} className="mt-4 bg-white/20" />
          </CardContent>
        </Card>
      )}
      
      {/* Privacy Presets */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Scissors className="w-5 h-5" />
            {t('privacy.privacyPresets')}
          </CardTitle>
          <CardDescription>
            {t('privacy.presetDescription')}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {presets.map((preset) => (
              <button
                key={preset.id}
                onClick={() => applyPreset(preset.id)}
                disabled={saving || dashboard?.privacy_preset === preset.id}
                className={`p-4 rounded-lg border-2 text-left transition-all ${
                  dashboard?.privacy_preset === preset.id
                    ? 'border-[var(--gcn-brand-primary)] bg-[var(--gcn-brand-primary)]/10'
                    : 'border-slate-200 hover:border-[var(--gcn-brand-primary)]'
                }`}
              >
                <div className="flex items-center gap-2 mb-2">
                  <Globe className="w-5 h-5" />
                  <span className="font-semibold">{preset.name}</span>
                </div>
                <p className="text-sm text-slate-600">{preset.description}</p>
              </button>
            ))}
          </div>
        </CardContent>
      </Card>
      
      {/* Navigation Tabs */}
      <div className="flex overflow-x-auto gap-2 pb-2">
        {sections.map((section) => (
          <Button
            key={section.id}
            variant={activeSection === section.id ? 'default' : 'outline'}
            onClick={() => setActiveSection(section.id)}
            className="flex items-center gap-2 whitespace-nowrap"
          >
            <section.icon className="w-4 h-4" />
            {section.label}
          </Button>
        ))}
      </div>
      
      {/* Section Content */}
      {activeSection === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Profile Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Eye className="w-5 h-5" />
                {t('privacy.profileSummary')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span>{t('privacy.profileVisibility')}</span>
                <Badge variant="outline">{dashboard?.profile?.visibility || 'public'}</Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.showInSearch')}</span>
                <Badge variant={dashboard?.profile?.show_in_search ? 'default' : 'destructive'}>
                  {dashboard?.profile?.show_in_search ? t('common.yes') : t('common.no')}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.allowIndexing')}</span>
                <Badge variant={dashboard?.profile?.allow_indexing ? 'default' : 'destructive'}>
                  {dashboard?.profile?.allow_indexing ? t('common.yes') : t('common.no')}
                </Badge>
              </div>
            </CardContent>
          </Card>
          
          {/* Security Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <LockKey className="w-5 h-5" />
                {t('privacy.securitySummary')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span>{t('privacy.twoFactor')}</span>
                <Badge variant={dashboard?.security?.two_factor_enabled ? 'default' : 'destructive'}>
                  {dashboard?.security?.two_factor_enabled ? t('common.enabled') : t('common.disabled')}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.loginAlerts')}</span>
                <Badge variant={dashboard?.security?.login_alerts_enabled ? 'default' : 'outline'}>
                  {dashboard?.security?.login_alerts_enabled ? t('common.enabled') : t('common.disabled')}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.trustedDevices')}</span>
                <span className="font-medium">{dashboard?.security?.trusted_devices_count || 0}</span>
              </div>
            </CardContent>
          </Card>
          
          {/* Data Collection Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ChartLine className="w-5 h-5" />
                {t('privacy.dataCollectionSummary')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span>{t('privacy.analytics')}</span>
                <Badge variant={dashboard?.data_collection?.allow_analytics ? 'default' : 'outline'}>
                  {dashboard?.data_collection?.allow_analytics ? t('common.allowed') : t('common.blocked')}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.personalizedAds')}</span>
                <Badge variant={!dashboard?.data_collection?.allow_personalized_ads ? 'default' : 'destructive'}>
                  {!dashboard?.data_collection?.allow_personalized_ads ? t('common.blocked') : t('common.allowed')}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.cookieConsent')}</span>
                <Badge variant="outline">{dashboard?.data_collection?.cookie_consent || 'necessary'}</Badge>
              </div>
            </CardContent>
          </Card>
          
          {/* Blocking Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <UserMinus className="w-5 h-5" />
                {t('privacy.blockingSummary')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span>{t('privacy.blockedUsers')}</span>
                <span className="font-medium">{dashboard?.blocking?.blocked_count || 0}</span>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.mutedUsers')}</span>
                <span className="font-medium">{dashboard?.blocking?.muted_count || 0}</span>
              </div>
              <div className="flex justify-between">
                <span>{t('privacy.connectedApps')}</span>
                <span className="font-medium">{dashboard?.apps?.connected_apps_count || 0}</span>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* Profile Visibility Section */}
      {activeSection === 'profile' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Eye className="w-5 h-5" />
              {t('privacy.profileVisibility')}
            </CardTitle>
            <CardDescription>
              {t('privacy.profileVisibilityDesc')}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.profileVisibility')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.profileVisibilityDesc')}</p>
                </div>
                <Select
                  value={dashboard?.profile?.visibility || 'public'}
                  onValueChange={(value) => updateSetting('profile_visibility', value)}
                >
                  <SelectTrigger className="w-40">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="public">{t('privacy.public')}</SelectItem>
                    <SelectItem value="friends_only">{t('privacy.friendsOnly')}</SelectItem>
                    <SelectItem value="private">{t('privacy.private')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showInSearch')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showInSearchDesc')}</p>
                </div>
                <Switch
                  checked={dashboard?.profile?.show_in_search ?? true}
                  onCheckedChange={(checked) => updateSetting('show_in_search', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.allowIndexing')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.allowIndexingDesc')}</p>
                </div>
                <Switch
                  checked={dashboard?.profile?.allow_indexing ?? true}
                  onCheckedChange={(checked) => updateSetting('allow_indexing', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showSocialGraph')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showSocialGraphDesc')}</p>
                </div>
                <Switch
                  checked={dashboard?.profile?.show_social_graph ?? true}
                  onCheckedChange={(checked) => updateSetting('show_social_graph', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.allowGuestView')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.allowGuestViewDesc')}</p>
                </div>
                <Switch
                  checked={dashboard?.profile?.allow_guest_view ?? true}
                  onCheckedChange={(checked) => updateSetting('allow_guest_view', checked)}
                />
              </div>
            </div>
          </CardContent>
        </Card>
      )}
      
      {/* Security Section */}
      {activeSection === 'security' && (
        <div className="space-y-6">
          {/* Two-Factor Authentication */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Key className="w-5 h-5" />
                {t('privacy.twoFactorAuth')}
              </CardTitle>
              <CardDescription>
                {t('privacy.twoFactorDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${twoFactor?.two_factor_enabled ? 'bg-green-100' : 'bg-slate-200'}`}>
                    {twoFactor?.two_factor_enabled ? (
                      <CheckCircle className="w-5 h-5 text-green-600" />
                    ) : (
                      <Lock className="w-5 h-5 text-slate-500" />
                    )}
                  </div>
                  <div>
                    <p className="font-medium">{t('privacy.twoFactorEnabled')}</p>
                    <p className="text-sm text-slate-500">
                      {twoFactor?.two_factor_enabled 
                        ? `${t('common.enabled')} - ${twoFactor?.two_factor_method || 'authenticator'}`
                        : t('privacy.twoFactorNotEnabled')}
                    </p>
                  </div>
                </div>
                {twoFactor?.two_factor_enabled ? (
                  <Button variant="destructive" onClick={disable2FA}>
                    <X size={18} className="mr-2" />
                    {t('common.disable')}
                  </Button>
                ) : (
                  <Select onValueChange={(value) => enable2FA(value)}>
                    <SelectTrigger className="w-40">
                      <SelectValue placeholder={t('common.enable')} />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="authenticator">{t('privacy.authenticatorApp')}</SelectItem>
                      <SelectItem value="sms">{t('privacy.sms')}</SelectItem>
                      <SelectItem value="email">{t('privacy.email')}</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              </div>
              
              {twoFactor?.two_factor_enabled && (
                <div className="p-4 border rounded-lg">
                  <p className="font-medium mb-2">{t('privacy.backupCodes')}</p>
                  <p className="text-sm text-slate-500 mb-4">{t('privacy.backupCodesDesc')}</p>
                  <Button variant="outline" onClick={async () => {
                    <Key size={18} className="mr-2" />
                    const result = await privacyAPI.generateBackupCodes();
                    if (result.data?.codes) {
                      alert(`Backup codes: ${result.data.codes.join(', ')}\n\n${result.data.warning}`);
                    }
                  }}>
                    {t('privacy.generateBackupCodes')}
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Login Alerts */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Bell className="w-5 h-5" />
                {t('privacy.loginAlerts')}
              </CardTitle>
              <CardDescription>
                {t('privacy.loginAlertsDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.enableLoginAlerts')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.enableLoginAlertsDesc')}</p>
                </div>
                <Switch
                  checked={dashboard?.security?.login_alerts_enabled ?? true}
                  onCheckedChange={(checked) => updateSetting('login_alerts_enabled', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.emailAlerts')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.emailAlertsDesc')}</p>
                </div>
                <Switch
                  checked={settings?.login_alert_email ?? true}
                  onCheckedChange={(checked) => updateSetting('login_alert_email', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.smsAlerts')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.smsAlertsDesc')}</p>
                </div>
                <Switch
                  checked={settings?.login_alert_sms ?? false}
                  onCheckedChange={(checked) => updateSetting('login_alert_sms', checked)}
                />
              </div>
            </CardContent>
          </Card>
          
          {/* Trusted Devices */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Device className="w-5 h-5" />
                {t('privacy.trustedDevices')}
              </CardTitle>
              <CardDescription>
                {t('privacy.trustedDevicesDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-slate-500">{t('privacy.trustedDevicesCount')} {dashboard?.security?.trusted_devices_count || 0}</p>
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* Data Collection Section */}
      {activeSection === 'data' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ChartLine className="w-5 h-5" />
              {t('privacy.dataCollection')}
            </CardTitle>
            <CardDescription>
              {t('privacy.dataCollectionDesc')}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.allowAnalytics')}</p>
                <p className="text-sm text-slate-500">{t('privacy.allowAnalyticsDesc')}</p>
              </div>
              <Switch
                checked={dashboard?.data_collection?.allow_analytics ?? true}
                onCheckedChange={(checked) => updateSetting('allow_analytics', checked)}
              />
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.personalizedAds')}</p>
                <p className="text-sm text-slate-500">{t('privacy.personalizedAdsDesc')}</p>
              </div>
              <Switch
                checked={dashboard?.data_collection?.allow_personalized_ads ?? false}
                onCheckedChange={(checked) => updateSetting('allow_personalized_ads', checked)}
              />
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.dataResearch')}</p>
                <p className="text-sm text-slate-500">{t('privacy.dataResearchDesc')}</p>
              </div>
              <Switch
                checked={settings?.allow_data_research ?? false}
                onCheckedChange={(checked) => updateSetting('allow_data_research', checked)}
              />
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.activityTracking')}</p>
                <p className="text-sm text-slate-500">{t('privacy.activityTrackingDesc')}</p>
              </div>
              <Switch
                checked={settings?.allow_activity_tracking ?? true}
                onCheckedChange={(checked) => updateSetting('allow_activity_tracking', checked)}
              />
            </div>
            
            <div className="p-4 border rounded-lg">
              <p className="font-medium mb-2">{t('privacy.cookieConsent')}</p>
              <p className="text-sm text-slate-500 mb-4">{t('privacy.cookieConsentDesc')}</p>
              <Select
                value={dashboard?.data_collection?.cookie_consent || 'necessary'}
                onValueChange={(value) => updateSetting('cookie_consent', value)}
              >
                <SelectTrigger className="w-60">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="necessary">{t('privacy.necessary')}</SelectItem>
                  <SelectItem value="functional">{t('privacy.functional')}</SelectItem>
                  <SelectItem value="analytics">{t('privacy.analytics')}</SelectItem>
                  <SelectItem value="all">{t('privacy.all')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>
      )}
      
      {/* Content Sharing Section */}
      {activeSection === 'content' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="w-5 h-5" />
              {t('privacy.contentSharing')}
            </CardTitle>
            <CardDescription>
              {t('privacy.contentSharingDesc')}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="p-4 border rounded-lg">
              <p className="font-medium mb-2">{t('privacy.defaultPostVisibility')}</p>
              <p className="text-sm text-slate-500 mb-4">{t('privacy.defaultPostVisibilityDesc')}</p>
              <Select
                value={dashboard?.content?.default_visibility || 'public'}
                onValueChange={(value) => updateSetting('default_post_visibility', value)}
              >
                <SelectTrigger className="w-60">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="public">{t('privacy.public')}</SelectItem>
                  <SelectItem value="connections">{t('privacy.connections')}</SelectItem>
                  <SelectItem value="private">{t('privacy.private')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.allowTagging')}</p>
                <p className="text-sm text-slate-500">{t('privacy.allowTaggingDesc')}</p>
              </div>
              <Switch
                checked={dashboard?.content?.allow_tagging ?? true}
                onCheckedChange={(checked) => updateSetting('allow_tagging', checked)}
              />
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.allowSharing')}</p>
                <p className="text-sm text-slate-500">{t('privacy.allowSharingDesc')}</p>
              </div>
              <Switch
                checked={dashboard?.content?.allow_sharing ?? true}
                onCheckedChange={(checked) => updateSetting('allow_sharing', checked)}
              />
            </div>
            
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <p className="font-medium">{t('privacy.allowDownloads')}</p>
                <p className="text-sm text-slate-500">{t('privacy.allowDownloadsDesc')}</p>
              </div>
              <Switch
                checked={settings?.allow_downloads ?? false}
                onCheckedChange={(checked) => updateSetting('allow_downloads', checked)}
              />
            </div>
          </CardContent>
        </Card>
      )}
      
      {/* Activity Status Section */}
      {activeSection === 'activity' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <DeviceMobile className="w-5 h-5" />
                {t('privacy.activityStatus')}
              </CardTitle>
              <CardDescription>
                {t('privacy.activityStatusDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showActivityStatus')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showActivityStatusDesc')}</p>
                </div>
                <Switch
                  checked={settings?.show_activity_status ?? true}
                  onCheckedChange={(checked) => updateSetting('show_activity_status', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showOnlineStatus')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showOnlineStatusDesc')}</p>
                </div>
                <Switch
                  checked={settings?.show_online_status ?? true}
                  onCheckedChange={(checked) => updateSetting('show_online_status', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showLastActive')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showLastActiveDesc')}</p>
                </div>
                <Switch
                  checked={settings?.show_last_active ?? true}
                  onCheckedChange={(checked) => updateSetting('show_last_active', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showReadReceipts')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showReadReceiptsDesc')}</p>
                </div>
                <Switch
                  checked={settings?.show_read_receipts ?? true}
                  onCheckedChange={(checked) => updateSetting('show_read_receipts', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.showTypingIndicator')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.showTypingIndicatorDesc')}</p>
                </div>
                <Switch
                  checked={settings?.show_typing_indicator ?? true}
                  onCheckedChange={(checked) => updateSetting('show_typing_indicator', checked)}
                />
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MapPin className="w-5 h-5" />
                {t('privacy.locationSharing')}
              </CardTitle>
              <CardDescription>
                {t('privacy.locationSharingDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.enableLocationSharing')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.enableLocationSharingDesc')}</p>
                </div>
                <Switch
                  checked={settings?.location_sharing_enabled ?? false}
                  onCheckedChange={(checked) => updateSetting('location_sharing_enabled', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.shareExactLocation')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.shareExactLocationDesc')}</p>
                </div>
                <Switch
                  checked={settings?.share_exact_location ?? false}
                  onCheckedChange={(checked) => updateSetting('share_exact_location', checked)}
                />
              </div>
              
              <div className="p-4 border rounded-lg">
                <p className="font-medium mb-2">{t('privacy.locationVisibility')}</p>
                <Select
                  value={settings?.location_visibility || 'none'}
                  onValueChange={(value) => updateSetting('location_visibility', value)}
                >
                  <SelectTrigger className="w-60">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">{t('privacy.none')}</SelectItem>
                    <SelectItem value="public">{t('privacy.public')}</SelectItem>
                    <SelectItem value="friends">{t('privacy.friends')}</SelectItem>
                    <SelectItem value="private">{t('privacy.private')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="w-5 h-5" />
                {t('privacy.stories')}
              </CardTitle>
              <CardDescription>
                {t('privacy.storiesDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.enableStories')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.enableStoriesDesc')}</p>
                </div>
                <Switch
                  checked={settings?.stories_enabled ?? true}
                  onCheckedChange={(checked) => updateSetting('stories_enabled', checked)}
                />
              </div>
              
              <div className="p-4 border rounded-lg">
                <p className="font-medium mb-2">{t('privacy.storyVisibility')}</p>
                <Select
                  value={settings?.story_visibility || 'connections'}
                  onValueChange={(value) => updateSetting('story_visibility', value)}
                >
                  <SelectTrigger className="w-60">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="public">{t('privacy.public')}</SelectItem>
                    <SelectItem value="connections">{t('privacy.connections')}</SelectItem>
                    <SelectItem value="private">{t('privacy.private')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* Blocking & Muting Section */}
      {activeSection === 'blocking' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <UserMinus className="w-5 h-5" />
                {t('privacy.blockedUsers')}
              </CardTitle>
              <CardDescription>
                {t('privacy.blockedUsersDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {blockedUsers.length === 0 ? (
                <p className="text-slate-500 text-center py-8">{t('privacy.noBlockedUsers')}</p>
              ) : (
                <div className="space-y-2">
                  {blockedUsers.map((user) => (
                    <div key={user.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-slate-300 flex items-center justify-center">
                          <span className="text-sm font-medium">{user.full_name?.charAt(0) || '?'}</span>
                        </div>
                        <div>
                          <p className="font-medium">{user.full_name || 'Unknown User'}</p>
                          <p className="text-sm text-slate-500">{user.headline || ''}</p>
                        </div>
                      </div>
                      <Button variant="outline" size="sm" onClick={() => unblockUser(user.id)}>
                        <CheckCircle size={16} className="mr-2" />
                        {t('common.unblock')}
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Pause className="w-5 h-5" />
                {t('privacy.mutedUsers')}
              </CardTitle>
              <CardDescription>
                {t('privacy.mutedUsersDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {mutedUsers.length === 0 ? (
                <p className="text-slate-500 text-center py-8">{t('privacy.noMutedUsers')}</p>
              ) : (
                <div className="space-y-2">
                  {mutedUsers.map((user) => (
                    <div key={user.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-slate-300 flex items-center justify-center">
                          <span className="text-sm font-medium">{user.full_name?.charAt(0) || '?'}</span>
                        </div>
                        <div>
                          <p className="font-medium">{user.full_name || 'Unknown User'}</p>
                          <p className="text-sm text-slate-500">{user.headline || ''}</p>
                        </div>
                      </div>
                      <Button variant="outline" size="sm" onClick={() => unmuteUser(user.id)}>
                        {t('common.unmute')}
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* Connected Apps Section */}
      {activeSection === 'apps' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AppWindow className="w-5 h-5" />
                {t('privacy.connectedApps')}
              </CardTitle>
              <CardDescription>
                {t('privacy.connectedAppsDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {connectedApps.length === 0 ? (
                <p className="text-slate-500 text-center py-8">{t('privacy.noConnectedApps')}</p>
              ) : (
                <div className="space-y-2">
                  {connectedApps.map((app, index) => (
                    <div key={index} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                      <div>
                        <p className="font-medium">{app.app_id || 'Unknown App'}</p>
                        <p className="text-sm text-slate-500">{app.permissions?.join(', ') || 'No permissions'}</p>
                        <p className="text-xs text-slate-400">{t('privacy.connectedAt')} {new Date(app.connected_at).toLocaleDateString()}</p>
                      </div>
                      <Button variant="destructive" size="sm" onClick={() => revokeApp(app.app_id)}>
                        {t('common.revoke')}
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Gear className="w-5 h-5" />
                {t('privacy.appPermissions')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.allowOAuthLogin')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.allowOAuthLoginDesc')}</p>
                </div>
                <Switch
                  checked={settings?.allow_oauth_login ?? true}
                  onCheckedChange={(checked) => updateSetting('allow_oauth_login', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.allowAppDataSharing')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.allowAppDataSharingDesc')}</p>
                </div>
                <Switch
                  checked={settings?.allow_app_data_sharing ?? false}
                  onCheckedChange={(checked) => updateSetting('allow_app_data_sharing', checked)}
                />
              </div>
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* GDPR/CCPA Compliance Section */}
      {activeSection === 'compliance' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5" />
                {t('privacy.consentPreferences')}
              </CardTitle>
              <CardDescription>
                {t('privacy.consentPreferencesDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.dataProcessingConsent')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.dataProcessingConsentDesc')}</p>
                </div>
                <Switch
                  checked={compliance?.data_processing_consent ?? false}
                  onCheckedChange={(checked) => updateConsent('data_processing_consent', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.marketingConsent')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.marketingConsentDesc')}</p>
                </div>
                <Switch
                  checked={compliance?.marketing_consent ?? false}
                  onCheckedChange={(checked) => updateConsent('marketing_consent', checked)}
                />
              </div>
              
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <p className="font-medium">{t('privacy.thirdPartyConsent')}</p>
                  <p className="text-sm text-slate-500">{t('privacy.thirdPartyConsentDesc')}</p>
                </div>
                <Switch
                  checked={compliance?.third_party_consent ?? false}
                  onCheckedChange={(checked) => updateConsent('third_party_consent', checked)}
                />
              </div>
              
              <div className="p-4 border rounded-lg">
                <p className="font-medium mb-2">{t('privacy.dataRetention')}</p>
                <p className="text-sm text-slate-500 mb-4">{t('privacy.dataRetentionDesc')}</p>
                <Select
                  value={compliance?.data_retention_period || 'indefinite'}
                  onValueChange={(value) => privacyAPI.updateRetention({ data_retention_period: value })}
                >
                  <SelectTrigger className="w-60">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="6months">{t('privacy.sixMonths')}</SelectItem>
                    <SelectItem value="1year">{t('privacy.oneYear')}</SelectItem>
                    <SelectItem value="2years">{t('privacy.twoYears')}</SelectItem>
                    <SelectItem value="indefinite">{t('privacy.indefinite')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>
          
          <Card className="border-yellow-200 bg-yellow-50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-yellow-800">
                <WarningCircle className="w-5 h-5" />
                {t('privacy.yourDataRights')}
              </CardTitle>
              <CardDescription className="text-yellow-700">
                {t('privacy.yourDataRightsDesc')}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 bg-white rounded-lg border">
                <div className="flex items-center gap-3 mb-2">
                  <Download className="w-5 h-5 text-blue-600" />
                  <p className="font-medium">{t('privacy.rightToAccess')}</p>
                </div>
                <p className="text-sm text-slate-600 mb-4">{t('privacy.rightToAccessDesc')}</p>
                <Button onClick={requestDataExport}>
                  <Download size={18} className="mr-2" />
                  {t('privacy.requestDataExport')}
                </Button>
              </div>
              
              <div className="p-4 bg-white rounded-lg border">
                <div className="flex items-center gap-3 mb-2">
                  <Trash className="w-5 h-5 text-red-600" />
                  <p className="font-medium">{t('privacy.rightToDelete')}</p>
                </div>
                <p className="text-sm text-slate-600 mb-4">{t('privacy.rightToDeleteDesc')}</p>
                <Button variant="destructive" onClick={requestDataDeletion}>
                  <Trash size={18} className="mr-2" />
                  {t('privacy.requestDataDeletion')}
                </Button>
              </div>
              
              {compliance?.last_privacy_review && (
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <Clock className="w-4 h-4" />
                  {t('privacy.lastPrivacyReview')} {new Date(compliance.last_privacy_review).toLocaleDateString()}
                </div>
              )}
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Info className="w-5 h-5" />
                {t('privacy.aboutPrivacyPolicy')}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-slate-600 mb-4">
                {t('privacy.privacyPolicyInfo')}
              </p>
              <Button variant="outline">
                <FileText size={18} className="mr-2" />
                {t('privacy.viewPrivacyPolicy')}
              </Button>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

export default PrivacyDashboard;