import React from "react";
import { useTranslation } from "react-i18next";
import { PWASettings } from "../../common/PWAInstallPrompt";
import { DeviceMobile } from "@phosphor-icons/react";

const AppTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col min-h-0" data-testid="settings-app-panel">
      <div className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2">
        <h2
          className="text-lg font-serif font-bold text-slate-900 flex items-center gap-2"
          data-testid="settings-app-title"
        >
          <DeviceMobile
            size={22}
            weight="duotone"
            className="text-[var(--gcn-brand-primary)] flex-shrink-0"
          />
          {t("settings.app")}
        </h2>
        <p
          className="text-sm text-slate-600 mt-1"
          data-testid="settings-app-description"
        >
          {t("settings.appDescription")}
        </p>
      </div>
      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4">
        <PWASettings />
      </div>
    </div>
  );
};

export default AppTabPanel;
