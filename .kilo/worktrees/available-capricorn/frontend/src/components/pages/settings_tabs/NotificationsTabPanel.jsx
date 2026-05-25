import React from "react";
import { Bell } from "@phosphor-icons/react";
import { DigestPreferences } from "../../common/DigestPreferences";
import { PushNotificationSettings } from "../SettingsPushNotifications";

const NotificationsTabPanel = () => {
  return (
    <div
      className="flex flex-col min-h-0"
      data-testid="settings-notifications-panel"
    >
      <div className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2">
        <h2
          className="text-lg font-serif font-bold text-slate-900 flex items-center gap-2"
          data-testid="settings-notifications-title"
        >
          <Bell
            size={22}
            weight="duotone"
            className="text-[var(--gcn-brand-primary)] flex-shrink-0"
          />
          Notification Preferences
        </h2>
        <p
          className="text-sm text-slate-600 mt-1"
          data-testid="settings-notifications-description"
        >
          Manage how and when you receive notifications
        </p>
      </div>
      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4 space-y-4">
        <div data-testid="settings-digest-section">
          <DigestPreferences />
        </div>

        <div
          className="border-t border-slate-200 pt-4"
          data-testid="settings-push-section"
        >
          <PushNotificationSettings />
        </div>
      </div>
    </div>
  );
};

export default NotificationsTabPanel;
