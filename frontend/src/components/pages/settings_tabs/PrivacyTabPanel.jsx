import React from "react";
import { useTranslation } from "react-i18next";
import { PrivacyDashboard } from "../../common/PrivacyDashboard";
import { Lock } from "@phosphor-icons/react";

const PrivacyTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col min-h-0" data-testid="settings-privacy-panel">
      <div className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2">
        <h2
          className="text-lg font-serif font-bold text-slate-900 flex items-center gap-2"
          data-testid="settings-privacy-title"
        >
          <Lock
            size={22}
            weight="duotone"
            className="text-[var(--gcn-brand-primary)] flex-shrink-0"
          />
          Privacy & Security
        </h2>
        <p
          className="text-sm text-slate-600 mt-1"
          data-testid="settings-privacy-description"
        >
          Manage your privacy settings and data controls
        </p>
      </div>
      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4">
        <PrivacyDashboard />
      </div>
    </div>
  );
};

export default PrivacyTabPanel;
