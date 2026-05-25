import React from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../ui/button";
import { E2EKeyManagement } from "../../common/E2EKeyManagement";
import { Shield } from "@phosphor-icons/react";

const SecurityTabPanel = ({ twoFactorEnabled, onOpenTwoFactorSetup }) => {
  const { t } = useTranslation();

  return (
    <div
      className="flex flex-col min-h-0"
      data-testid="settings-security-panel"
    >
      <div className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2">
        <h2
          className="text-lg font-serif font-bold text-slate-900 flex items-center gap-2"
          data-testid="settings-security-title"
        >
          <Shield
            size={22}
            weight="duotone"
            className="text-[var(--gcn-brand-primary)] flex-shrink-0"
          />
          {t("settings.security")}
        </h2>
        <p
          className="text-sm text-slate-600 mt-1"
          data-testid="settings-security-description"
        >
          {t("settings.securityDescription")}
        </p>
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4 space-y-4">
        {/* Two-Factor Authentication Section */}
        <div
          className="p-3 border border-slate-200 rounded-lg bg-slate-50"
          data-testid="settings-2fa-section"
        >
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-2">
            <div className="flex-1 min-w-0">
              <h3
                className="text-base font-semibold"
                data-testid="settings-2fa-title"
              >
                {t("settings.twoFactor.enable2FATitle")}
              </h3>
              <p className="text-sm text-slate-600 mt-1">
                {t("settings.twoFactor.enable2FADescription")}
              </p>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              {twoFactorEnabled && (
                <span
                  className="px-2 py-0.5 bg-green-100 text-green-800 rounded-full text-xs font-medium"
                  data-testid="settings-2fa-enabled-badge"
                >
                  {t("settings.twoFactor.enabled")}
                </span>
              )}
              <Button
                onClick={onOpenTwoFactorSetup}
                variant={twoFactorEnabled ? "outline" : "default"}
                size="sm"
                className="w-full sm:w-auto"
                data-testid="settings-2fa-toggle-btn"
              >
                {twoFactorEnabled
                  ? t("settings.twoFactor.manage2FA")
                  : t("settings.twoFactor.enable2FA")}
              </Button>
            </div>
          </div>
          {twoFactorEnabled && (
            <p
              className="text-sm text-slate-600"
              data-testid="settings-2fa-active-text"
            >
              {t("settings.twoFactor.protectionActive")}
            </p>
          )}
        </div>

        {/* E2E Key Management */}
        <div className="min-h-0" data-testid="settings-e2e-section">
          <h3
            className="text-base font-semibold mb-2"
            data-testid="settings-e2e-title"
          >
            End-to-End Encryption
          </h3>
          <div className="overflow-y-auto max-h-[300px]">
            <E2EKeyManagement />
          </div>
        </div>
      </div>
    </div>
  );
};

export default SecurityTabPanel;
