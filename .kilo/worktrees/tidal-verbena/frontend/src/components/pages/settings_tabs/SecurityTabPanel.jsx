import React from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../../ui/button';
import { E2EKeyManagement } from '../../common/E2EKeyManagement';
import { Shield } from '@phosphor-icons/react';

const SecurityTabPanel = ({ twoFactorEnabled, onOpenTwoFactorSetup }) => {
  const { t } = useTranslation();

  return (
    <div className="p-4 sm:p-6" data-testid="settings-security-panel">
      <div className="mb-4 sm:mb-6">
        <h2 className="text-lg sm:text-xl font-serif font-bold text-slate-900 flex items-center gap-2" data-testid="settings-security-title">
          <Shield size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
          {t('settings.security')}
        </h2>
        <p className="text-sm text-slate-600 mt-1" data-testid="settings-security-description">
          {t('settings.securityDescription')}
        </p>
      </div>

      {/* Two-Factor Authentication Section */}
      <div
        className="mb-6 sm:mb-8 p-4 sm:p-6 border border-slate-200 rounded-lg bg-slate-50"
        data-testid="settings-2fa-section"
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 sm:gap-0 mb-4">
          <div className="flex-1 min-w-0">
            <h3 className="text-base sm:text-lg font-semibold" data-testid="settings-2fa-title">
              {t('settings.twoFactor.enable2FATitle')}
            </h3>
            <p className="text-sm text-slate-600">
              {t('settings.twoFactor.enable2FADescription')}
            </p>
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            {twoFactorEnabled && (
              <span
                className="px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs sm:text-sm font-medium"
                data-testid="settings-2fa-enabled-badge"
              >
                {t('settings.twoFactor.enabled')}
              </span>
            )}
            <Button
              onClick={onOpenTwoFactorSetup}
              variant={twoFactorEnabled ? "outline" : "default"}
              className="w-full sm:w-auto"
              data-testid="settings-2fa-toggle-btn"
            >
              {twoFactorEnabled ? t('settings.twoFactor.manage2FA') : t('settings.twoFactor.enable2FA')}
            </Button>
          </div>
        </div>
        {twoFactorEnabled && (
          <p className="text-sm text-slate-600" data-testid="settings-2fa-active-text">
            {t('settings.twoFactor.protectionActive')}
          </p>
        )}
      </div>

      {/* E2E Key Management */}
      <div className="mb-6 sm:mb-8" data-testid="settings-e2e-section">
        <h3 className="text-base sm:text-lg font-semibold mb-4" data-testid="settings-e2e-title">End-to-End Encryption</h3>
        <E2EKeyManagement />
      </div>
    </div>
  );
};

export default SecurityTabPanel;
