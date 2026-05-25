import React from 'react';
import { useTranslation } from 'react-i18next';
import ThemeToggle from '../../common/ThemeToggle';
import { PaintBrush } from '@phosphor-icons/react';

const AppearanceTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div className="p-4 sm:p-6" data-testid="settings-appearance-panel">
      <div className="mb-4 sm:mb-6">
        <h2 className="text-lg sm:text-xl font-serif font-bold flex items-center gap-2 text-slate-900 dark:text-white" data-testid="settings-appearance-title">
          <PaintBrush size={22} weight="duotone" className="text-[var(--gcn-brand-primary)] flex-shrink-0" />
          {t('settings.appearance')}
        </h2>
        <p className="text-sm mt-1 text-slate-600 dark:text-slate-400" data-testid="settings-appearance-description">{t('settings.customizeAppearance')}</p>
      </div>
      <div className="space-y-4 sm:space-y-6">
        <div data-testid="settings-theme-selector">
          <label className="block text-sm font-medium mb-3 text-slate-900 dark:text-white">{t('settings.theme')}</label>
          <ThemeToggle variant="dropdown" />
        </div>
        <div className="mt-4 p-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50" data-testid="settings-theme-help">
          <p className="text-sm text-slate-600 dark:text-slate-400">
            <strong className="text-slate-900 dark:text-white">{t('settings.lightMode')}</strong> — {t('settings.lightDesc')}<br />
            <strong className="text-slate-900 dark:text-white">{t('settings.darkMode')}</strong> — {t('settings.darkDesc')}<br />
            <strong className="text-slate-900 dark:text-white">System</strong> — {t('settings.systemDesc')}
          </p>
        </div>
      </div>
    </div>
  );
};

export default AppearanceTabPanel;
