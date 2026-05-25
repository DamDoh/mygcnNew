import React from 'react';
import { useTranslation } from 'react-i18next';
import { LanguageSelector } from '../../common/LanguageSelector';
import { Translate } from '@phosphor-icons/react';

const LanguageTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="p-4 sm:p-6" data-testid="settings-language-panel">
      <div className="mb-4 sm:mb-6">
        <h2 className="text-lg sm:text-xl font-serif font-bold text-slate-900 flex items-center gap-2" data-testid="settings-language-title">
          <Translate size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
          {t('settings.language')}
        </h2>
        <p className="text-sm text-slate-600 mt-1" data-testid="settings-language-description">{t('settings.chooseLanguageDesc')}</p>
      </div>
      <LanguageSelector variant="settings" />
    </div>
  );
};

export default LanguageTabPanel;
