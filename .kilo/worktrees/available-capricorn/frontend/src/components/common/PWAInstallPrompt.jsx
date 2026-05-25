import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { X, DeviceMobile, Download, Check, WifiHigh, Bell, Gear } from '@phosphor-icons/react';
import { installPWA, isRunningAsPWA, requestNotificationPermission } from '../../lib/pwa';
import AnalyticsService from '../../lib/analytics';
import { toast } from 'sonner';

export const PWAInstallPrompt = () => {
  const { t } = useTranslation();
  const [canInstall, setCanInstall] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const [isInstalled, setIsInstalled] = useState(false);
  const [installing, setInstalling] = useState(false);

  useEffect(() => {
    // Check if already installed
    if (isRunningAsPWA()) {
      setIsInstalled(true);
      return;
    }

    // Check if previously dismissed
    const wasDismissed = localStorage.getItem('gcn_pwa_dismissed');
    if (wasDismissed) {
      const dismissedAt = new Date(wasDismissed);
      const daysSinceDismissed = (Date.now() - dismissedAt.getTime()) / (1000 * 60 * 60 * 24);
      
      // Show again after 7 days
      if (daysSinceDismissed < 7) {
        setDismissed(true);
      }
    }

    // Listen for install prompt availability
    const handleInstallable = (e) => {
      setCanInstall(true);
      // Track install prompt impression
      AnalyticsService.trackPWAInstall('install_prompt_shown');
    };

    const handleInstalled = () => {
      setIsInstalled(true);
      setCanInstall(false);
      toast.success(t('toast.gcn_installed_successfully'));
      // Track successful installation
      AnalyticsService.trackPWAInstall('install_accepted');
    };

    window.addEventListener('pwaInstallable', handleInstallable);
    window.addEventListener('pwaInstalled', handleInstalled);

    // Check if already installable
    if (window.deferredPrompt) {
      setCanInstall(true);
      // Track install prompt impression (for already available prompts)
      AnalyticsService.trackPWAInstall('install_prompt_shown');
    }

    return () => {
      window.removeEventListener('pwaInstallable', handleInstallable);
      window.removeEventListener('pwaInstalled', handleInstalled);
    };
  }, []);

  const handleInstall = async () => {
    setInstalling(true);
    
    try {
      const installed = await installPWA();
      
      if (installed) {
        setIsInstalled(true);
        setCanInstall(false);
        // Track successful installation
        AnalyticsService.trackPWAInstall('install_accepted');
      } else {
        toast.info(t('toast.installation_cancelled'));
        // Track dismissed installation
        AnalyticsService.trackPWAInstall('install_dismissed');
      }
    } catch (error) {
      console.error('Install failed:', error);
      toast.error(t('toast.installation_failed'));
      // Track failed installation
      AnalyticsService.trackPWAInstall('install_failed', { error: error.message });
    } finally {
      setInstalling(false);
    }
  };

  const handleDismiss = () => {
    setDismissed(true);
    localStorage.setItem('gcn_pwa_dismissed', new Date().toISOString());
    // Track dismissal
    AnalyticsService.trackPWAInstall('install_dismissed');
  };

  if (isInstalled || dismissed || !canInstall) {
    return null;
  }

  return (
    <div className="fixed bottom-[calc(1rem+env(safe-area-inset-bottom,0px))] left-4 right-4 md:left-auto md:right-4 md:w-96 z-50 animate-slide-up">
      <div className="bg-[#0F2C59] text-white rounded-xl shadow-2xl overflow-hidden border border-[#1a4480]">
        {/* Header */}
        <div className="flex items-start justify-between p-4 pb-2">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-white rounded-xl flex items-center justify-center">
              <span className="text-2xl font-serif font-bold text-[#0F2C59]">G</span>
            </div>
             <div>
               <h3 className="font-semibold text-lg">Install GCN</h3>
               <p className="text-sm text-slate-500">Get the full app experience</p>
             </div>
          </div>
          <button 
            onClick={handleDismiss}
            className="p-3 hover:bg-white/10 rounded-lg transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
            aria-label="Dismiss"
          >
            <X size={24} />
          </button>
        </div>

        {/* Features */}
        <div className="px-4 py-3 space-y-2">
          <div className="flex items-center gap-3 text-sm">
            <WifiHigh size={18} className="text-[#D4AF37]" />
            <span>{t('pwa.worksOffline')}</span>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <Bell size={18} className="text-[#D4AF37]" />
            <span>{t('pwa.pushNotifications')}</span>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <DeviceMobile size={18} className="text-[#D4AF37]" />
            <span>{t('pwa.nativeAppFeel')}</span>
          </div>
        </div>

        {/* Actions */}
        <div className="p-4 pt-2 flex gap-3">
          <Button
            variant="ghost"
            onClick={handleDismiss}
            className="flex-1 text-white hover:bg-white/10"
          >
            {t('pwa.maybeLater')}
          </Button>
          <Button
            onClick={handleInstall}
            disabled={installing}
            className="flex-1 bg-[#D4AF37] text-[#0F2C59] hover:bg-[#c9a430] font-semibold"
          >
            {installing ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-2 border-[#0F2C59] border-t-transparent mr-2" />
                Installing...
              </>
            ) : (
              <>
                <Download size={18} className="mr-2" />
                Install
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

// Update available banner
export const PWAUpdateBanner = () => {
  const [updateAvailable, setUpdateAvailable] = useState(false);
  const [updating, setUpdating] = useState(false);

  useEffect(() => {
    const handleUpdate = () => {
      setUpdateAvailable(true);
    };

    window.addEventListener('swUpdate', handleUpdate);

    return () => {
      window.removeEventListener('swUpdate', handleUpdate);
    };
  }, []);

  const handleUpdate = async () => {
    setUpdating(true);
    
    try {
      const registration = await navigator.serviceWorker.getRegistration();
      if (registration?.waiting) {
        registration.waiting.postMessage({ type: 'SKIP_WAITING' });
      }
      
      // Reload after a short delay
      setTimeout(() => {
        window.location.reload();
      }, 500);
    } catch (error) {
      console.error('Update failed:', error);
      setUpdating(false);
    }
  };

  if (!updateAvailable) {
    return null;
  }

  return (
    <div className="fixed top-0 left-0 right-0 bg-[#D4AF37] text-[#0F2C59] py-2 px-4 z-50 flex items-center justify-center gap-4">
      <span className="text-sm font-medium">
        A new version of GCN is available!
      </span>
      <Button
        size="sm"
        onClick={handleUpdate}
        disabled={updating}
        className="bg-[#0F2C59] text-white hover:bg-[#1a3a6e] h-7 px-3"
      >
        {updating ? 'Updating...' : 'Update Now'}
      </Button>
    </div>
  );
};

// PWA Settings component for Settings page
export const PWASettings = () => {
  const { t } = useTranslation();
  const [isInstalled, setIsInstalled] = useState(false);
  const [notificationPermission, setNotificationPermission] = useState('default');
  const [swState, setSwState] = useState('unknown');
  const [canInstall, setCanInstall] = useState(false);
  const [installing, setInstalling] = useState(false);

  useEffect(() => {
    setIsInstalled(isRunningAsPWA());
    
    if ('Notification' in window) {
      setNotificationPermission(Notification.permission);
    }
    
    checkSwState();
    
    // Check if install is available
    if (window.deferredPrompt) {
      setCanInstall(true);
    }
  }, []);

  const checkSwState = async () => {
    if (!('serviceWorker' in navigator)) {
      setSwState('unsupported');
      return;
    }

    const registration = await navigator.serviceWorker.getRegistration();
    setSwState(registration ? 'active' : 'not-registered');
  };

  const handleEnableNotifications = async () => {
    const permission = await requestNotificationPermission();
    setNotificationPermission(permission);
    
    if (permission === 'granted') {
      toast.success(t('toast.notifications_enabled'));
    } else if (permission === 'denied') {
      toast.error(t('toast.notifications_blocked_please_enable_in_browser_settings'));
    }
  };

  const handleInstall = async () => {
    setInstalling(true);
    try {
      const installed = await installPWA();
      if (installed) {
        setIsInstalled(true);
        setCanInstall(false);
      } else {
        toast.info(t('toast.installation_cancelled'));
      }
    } catch (error) {
      toast.error(t('toast.installation_failed'));
    } finally {
      setInstalling(false);
    }
  };

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
        <DeviceMobile size={20} />
        {t('settings.app')}
      </h3>
      
      <div className="space-y-3">
        {/* Installation Status & Action */}
        <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
          <div className="flex items-center gap-3">
            <Download size={18} className="text-slate-600" />
            <span className="text-sm text-slate-700">{t('pwa.installApp')}</span>
          </div>
          {isInstalled ? (
            <span className="text-sm font-medium text-green-600 flex items-center gap-1">
              <Check size={16} />
              {t('pwa.installed')}
            </span>
          ) : canInstall ? (
            <Button
              size="sm"
              onClick={handleInstall}
              disabled={installing}
              className="h-7 px-3 text-xs bg-[var(--gcn-brand-primary)]"
            >
              {installing ? (
                <>
                  <div className="animate-spin rounded-full h-3 w-3 border-2 border-white border-t-transparent mr-1" />
                  Installing...
                </>
              ) : (
                <>
                  <Download size={12} className="mr-1" />
                  {t('pwa.installNow')}
                </>
              )}
            </Button>
          ) : (
            <span className="text-sm text-slate-500">
              {t('pwa.notInstallable')}
            </span>
          )}
        </div>

        {/* Service Worker Status */}
        <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
          <div className="flex items-center gap-3">
            <Gear size={18} className="text-slate-600" />
            <span className="text-sm text-slate-700">{t('pwa.offlineSupport')}</span>
          </div>
          <span className={`text-sm font-medium ${swState === 'active' ? 'text-green-600' : 'text-slate-500'}`}>
            {swState === 'active' ? (
              <span className="flex items-center gap-1">
                <Check size={16} />
                {t('pwa.active')}
              </span>
            ) : swState === 'unsupported' ? (
              t('pwa.notSupported')
            ) : (
              t('pwa.inactive')
            )}
          </span>
        </div>

        {/* Notifications */}
        <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
          <div className="flex items-center gap-3">
            <Bell size={18} className="text-slate-600" />
            <span className="text-sm text-slate-700">{t('pwa.pushNotifications')}</span>
          </div>
          {notificationPermission === 'granted' ? (
            <span className="text-sm font-medium text-green-600 flex items-center gap-1">
              <Check size={16} />
              {t('pwa.enabled')}
            </span>
          ) : notificationPermission === 'denied' ? (
            <span className="text-sm font-medium text-red-500">{t('pwa.blocked')}</span>
          ) : (
            <Button
              size="sm"
              variant="outline"
              onClick={handleEnableNotifications}
              className="h-7 px-3 text-xs"
            >
              {t('pwa.enable')}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};

export default PWAInstallPrompt;
