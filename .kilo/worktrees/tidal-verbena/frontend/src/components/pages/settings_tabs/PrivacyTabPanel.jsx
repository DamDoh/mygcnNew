import React from 'react';
import { useTranslation } from 'react-i18next';
import { PrivacyDashboard } from '../../common/PrivacyDashboard';
import { Lock } from '@phosphor-icons/react';

const PrivacyTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="p-4 sm:p-6" data-testid="settings-privacy-panel">
      <div className="mb-4 sm:mb-6">
        <h2 className="text-lg sm:text-xl font-serif font-bold text-slate-900 flex items-center gap-2" data-testid="settings-privacy-title">
          <Lock size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
          Privacy & Security
        </h2>
        <p className="text-sm text-slate-600 mt-1" data-testid="settings-privacy-description">Manage your privacy settings and data controls</p>
      </div>
      <PrivacyDashboard />
    </div>
  );
};

export default PrivacyTabPanel;
