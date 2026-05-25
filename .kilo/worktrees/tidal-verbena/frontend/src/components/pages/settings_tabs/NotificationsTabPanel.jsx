import React from 'react';
import { Bell } from '@phosphor-icons/react';
import { DigestPreferences } from '../../common/DigestPreferences';
import { PushNotificationSettings } from '../SettingsPushNotifications';

const NotificationsTabPanel = () => {
  return (
    <div className="p-4 sm:p-6 space-y-6" data-testid="settings-notifications-panel">
      <div data-testid="settings-digest-section">
        <div className="mb-4 sm:mb-6">
          <h2 className="text-lg sm:text-xl font-serif font-bold text-slate-900 flex items-center gap-2" data-testid="settings-notifications-title">
            <Bell size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
            Notification Preferences
          </h2>
          <p className="text-sm text-slate-600 mt-1" data-testid="settings-notifications-description">Manage how and when you receive notifications</p>
        </div>
        <DigestPreferences />
      </div>

      <div className="border-t border-slate-200 pt-6" data-testid="settings-push-section">
        <PushNotificationSettings />
      </div>
    </div>
  );
};

export default NotificationsTabPanel;
