import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { pushAPI, notificationsAPI } from '../../lib/api';
import { 
  requestNotificationPermission, 
  subscribeToPush, 
  unsubscribeFromPush,
  getPushSubscription,
  isPushSupported 
} from '../../lib/pwa';
import { toast } from 'sonner';
import { Switch } from '../ui/switch';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import {
  Bell,
  BellSlash as BellOff,
  ShieldCheck,
  DeviceMobile,
  CheckCircle,
  XCircle,
  ArrowClockwise
} from '@phosphor-icons/react';

export const PushNotificationSettings = () => {
  const { user } = useAuth();
  const { t } = useTranslation();
  const [pushSupported, setPushSupported] = useState(false);
  const [permission, setPermission] = useState('default');
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(false);
  const [loadingKeys, setLoadingKeys] = useState([]);
  const [settings, setSettings] = useState({
    push_enabled: true,
    push_new_message: true,
    push_connection_request: true,
    push_post_reaction: true,
    push_event_reminder: true,
    push_weekly_digest: false
  });

  useEffect(() => {
    checkPushStatus();
  }, []);

  const checkPushStatus = async () => {
    setChecking(true);
    try {
      // Check if push is supported
      const supported = isPushSupported();
      setPushSupported(supported);

      // Check notification permission
      if ('Notification' in window) {
        setPermission(Notification.permission);
      }

      // Check existing subscription
      const sub = await getPushSubscription();
      setSubscription(sub);

      // Load notification preferences from backend
       try {
         const prefsResponse = await notificationsAPI.getPreferences();
         const prefs = prefsResponse.data;
         setSettings({
           push_enabled: prefs.push_enabled ?? true,
           // FIXED: Map to correct backend field names
           push_new_message: prefs.new_messages ?? true,  // Backend uses new_messages for new messages
           push_connection_request: prefs.connection_requests ?? true,
           push_post_reaction: prefs.post_reactions ?? true,
           push_event_reminder: prefs.event_rsvps ?? true,
           push_weekly_digest: prefs.weekly_digest ?? false
         });
       } catch (error) {
         console.error('Failed to load notification preferences:', error);
         // Keep default settings
       }
    } catch (error) {
      console.error('Failed to check push status:', error);
    } finally {
      setChecking(false);
    }
  };

  const handleEnablePush = async () => {
    setLoading(true);
    try {
      // Request permission
      const perm = await requestNotificationPermission();
      if (perm !== 'granted') {
        toast.error(t('toast.notifications_blocked_please_enable_in_browser_settings'));
        setPermission(perm);
        return;
      }

      setPermission('granted');

      // Get VAPID public key from backend
      let vapidPublicKey;
      try {
        const response = await pushAPI.getVapidPublicKey();
        vapidPublicKey = response.data.publicKey;
      } catch (error) {
        console.error('Failed to fetch VAPID key:', error);
        toast.error('Failed to get push configuration from server');
        return;
      }

      // Subscribe to push
      const subscription = await subscribeToPush(vapidPublicKey);
      if (!subscription) {
        toast.error(t('toast.failed_to_enable_push'));
        return;
      }

      // Save subscription to backend
      try {
        await pushAPI.subscribe({
          endpoint: subscription.endpoint,
          keys: subscription.keys,
          device_id: subscription.deviceId || `device-${Date.now()}`,
          device_name: 'Web Browser',
          platform: 'web'
        });
        setSubscription(subscription);
        toast.success(t('toast.push_notifications_enabled'));
      } catch (error) {
        console.error('Failed to save subscription:', error);
        toast.error(t('toast.failed_to_enable_push'));
      }
    } catch (error) {
      console.error('Failed to enable push:', error);
      toast.error(t('toast.failed_to_enable_push'));
    } finally {
      setLoading(false);
    }
  };

  const handleDisablePush = async () => {
    setLoading(true);
    try {
      const success = await unsubscribeFromPush();
      if (success) {
        // Notify backend to remove subscription
        try {
          await pushAPI.unsubscribe(subscription?.endpoint);
        } catch (error) {
          console.error('Failed to notify backend of unsubscription:', error);
        }
        setSubscription(null);
        toast.success(t('toast.push_notifications_disabled'));
      } else {
        toast.error(t('toast.failed_to_disable_push'));
      }
    } catch (error) {
      console.error('Failed to disable push:', error);
      toast.error(t('toast.failed_to_disable_push'));
    } finally {
      setLoading(false);
    }
  };

  const handleSettingChange = async (key, value) => {
    const previousSettings = settings;
    const newSettings = { ...settings, [key]: value };
    
    // Show loading state for this specific toggle
    setLoadingKeys(prev => [...prev, key]);
    setSettings(newSettings);

     try {
       // FIXED: Map frontend field names to backend field names
       const backendData = {
         push_enabled: newSettings.push_enabled,
         new_messages: newSettings.push_new_message,  // Backend field
         connection_requests: newSettings.push_connection_request,
         post_reactions: newSettings.push_post_reaction,
         event_rsvps: newSettings.push_event_reminder,
         weekly_digest: newSettings.push_weekly_digest
       };
       
       await notificationsAPI.updatePreferences(backendData);
     } catch (error) {
       console.error('Failed to save push settings:', error);
       // Revert on error
       setSettings(previousSettings);
       toast.error('Failed to save preference');
     } finally {
       setLoadingKeys(prev => prev.filter(k => k !== key));
     }
  };

  if (checking) {
    return (
      <div className="p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center">
            <ArrowClockwise size={20} className="text-slate-400 animate-spin" />
          </div>
          <div>
            <h3 className="font-semibold text-slate-900">Checking push notification status...</h3>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Push Notification Status */}
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
            {permission === 'granted' && subscription ? (
              <CheckCircle size={20} className="text-green-600" />
            ) : (
              <Bell size={20} className="text-blue-600" />
            )}
          </div>
          <div>
            <h3 className="font-semibold text-slate-900">Push Notifications</h3>
            <p className="text-sm text-slate-500">
              Receive notifications even when the app is closed
            </p>
          </div>
          {!pushSupported && (
            <Badge variant="secondary" className="ml-auto">
              Not Supported
            </Badge>
          )}
          {permission === 'granted' && subscription && (
            <Badge variant="success" className="ml-auto">
              Enabled
            </Badge>
          )}
        </div>

        {!pushSupported ? (
          <div className="text-sm text-slate-500">
            Your browser doesn't support push notifications. Please try Chrome, Firefox, or Edge.
          </div>
        ) : permission === 'granted' && subscription ? (
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-sm text-green-600">
              <CheckCircle size={16} />
              Push notifications are enabled
            </div>
            <div className="text-xs text-slate-500 bg-slate-50 p-3 rounded-lg">
              Subscription active • You'll receive notifications for important updates
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleDisablePush}
              disabled={loading}
              className="text-red-600 hover:text-red-700 hover:border-red-200"
            >
              {loading ? 'Disabling...' : 'Disable Push Notifications'}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="text-sm text-slate-500">
              Enable push notifications to receive alerts even when you're not actively using the app.
            </div>
            <Button
              onClick={handleEnablePush}
              disabled={loading || permission === 'denied'}
              className="w-full sm:w-auto"
            >
              {loading ? 'Enabling...' : 'Enable Push Notifications'}
            </Button>
            {permission === 'denied' && (
              <div className="text-xs text-red-500">
                You've blocked notifications. Please enable them in your browser settings.
              </div>
            )}
          </div>
        )}
      </div>

      {/* Push Notification Preferences */}
      {(permission === 'granted' || settings.push_enabled) && (
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
            <Bell size={18} className="text-[var(--gcn-brand-primary)]" />
            Notification Preferences
          </h3>
          <p className="text-sm text-slate-500 mb-4">
            Choose which types of notifications you want to receive
          </p>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-green-100 flex items-center justify-center">
                  <DeviceMobile size={16} className="text-green-600" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">Push Notifications</label>
                  <p className="text-xs text-slate-500">Receive push notifications on your device</p>
                </div>
              </div>
              <Switch
                checked={settings.push_enabled}
                onCheckedChange={(checked) => handleSettingChange('push_enabled', checked)}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
                  <Bell size={16} className="text-blue-600" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">New Messages</label>
                  <p className="text-xs text-slate-500">Get notified when you receive a new message</p>
                </div>
              </div>
              <Switch
                checked={settings.push_new_message}
                onCheckedChange={(checked) => handleSettingChange('push_new_message', checked)}
                disabled={!settings.push_enabled}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-purple-100 flex items-center justify-center">
                  <ShieldCheck size={16} className="text-purple-600" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">Connection Requests</label>
                  <p className="text-xs text-slate-500">Be notified when someone wants to connect</p>
                </div>
              </div>
              <Switch
                checked={settings.push_connection_request}
                onCheckedChange={(checked) => handleSettingChange('push_connection_request', checked)}
                disabled={!settings.push_enabled}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-amber-100 flex items-center justify-center">
                  <Bell size={16} className="text-amber-600" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">Post Reactions</label>
                  <p className="text-xs text-slate-500">Get notified when someone reacts to your posts</p>
                </div>
              </div>
              <Switch
                checked={settings.push_post_reaction}
                onCheckedChange={(checked) => handleSettingChange('push_post_reaction', checked)}
                disabled={!settings.push_enabled}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-cyan-100 flex items-center justify-center">
                  <Bell size={16} className="text-cyan-600" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">Event Reminders</label>
                  <p className="text-xs text-slate-500">Get reminders for upcoming events</p>
                </div>
              </div>
              <Switch
                checked={settings.push_event_reminder}
                onCheckedChange={(checked) => handleSettingChange('push_event_reminder', checked)}
                disabled={!settings.push_enabled}
              />
            </div>

            <div className="flex items-center justify-between py-3">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center">
                  <Bell size={16} className="text-slate-400" />
                </div>
                <div>
                  <label className="font-medium text-slate-900">Weekly Digest</label>
                  <p className="text-xs text-slate-500">Receive a weekly summary of your activity</p>
                </div>
              </div>
              <Switch
                checked={settings.push_weekly_digest}
                onCheckedChange={(checked) => handleSettingChange('push_weekly_digest', checked)}
                disabled={!settings.push_enabled}
              />
            </div>
          </div>
        </div>
      )}

      {/* Service Worker Status */}
      <div className="bg-slate-50 rounded-xl border border-slate-200 p-4">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <ShieldCheck size={14} />
          <span>Push notifications use encrypted service worker connections</span>
        </div>
      </div>
    </div>
  );
};

export default PushNotificationSettings;