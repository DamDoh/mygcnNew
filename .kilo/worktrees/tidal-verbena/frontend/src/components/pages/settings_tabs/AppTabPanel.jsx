import React from 'react';
import { useTranslation } from 'react-i18next';
import { PWASettings } from '../../common/PWAInstallPrompt';
import { DeviceMobile } from '@phosphor-icons/react';

const AppTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="p-4 sm:p-6" data-testid="settings-app-panel">
      <div className="mb-4 sm:mb-6">
        <h2 className="text-lg sm:text-xl font-serif font-bold text-slate-900 flex items-center gap-2" data-testid="settings-app-title">
          <DeviceMobile size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
          {t('settings.app')}
        </h2>
        <p className="text-sm text-slate-600 mt-1" data-testid="settings-app-description">{t('settings.appDescription')}</p>
      </div>
      <PWASettings />
    </div>
  );
};

export default AppTabPanel;
