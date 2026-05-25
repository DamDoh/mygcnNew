import React from "react";
import { useTranslation } from "react-i18next";
import ThemeToggle from "../../common/ThemeToggle";
import { PaintBrush } from "@phosphor-icons/react";

const AppearanceTabPanel = () => {
  const { t } = useTranslation();

  return (
    <div
      className="flex flex-col min-h-0"
      data-testid="settings-appearance-panel"
    >
      <div className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2">
        <h2
          className="text-lg font-serif font-bold flex items-center gap-2 text-slate-900 dark:text-white"
          data-testid="settings-appearance-title"
        >
          <PaintBrush
            size={22}
            weight="duotone"
            className="text-[var(--gcn-brand-primary)] flex-shrink-0"
          />
          {t("settings.appearance")}
        </h2>
        <p
          className="text-sm mt-1 text-slate-600 dark:text-slate-400"
          data-testid="settings-appearance-description"
        >
          {t("settings.customizeAppearance")}
        </p>
      </div>
      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4">
        <div className="space-y-4">
          <div data-testid="settings-theme-selector">
            <label className="block text-sm font-medium mb-2 text-slate-900 dark:text-white">
              {t("settings.theme")}
            </label>
            <ThemeToggle variant="dropdown" />
          </div>
          <div
            className="mt-3 p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50"
            data-testid="settings-theme-help"
          >
            <p className="text-sm text-slate-600 dark:text-slate-400">
              <strong className="text-slate-900 dark:text-white">
                {t("settings.lightMode")}
              </strong>{" "}
              — {t("settings.lightDesc")}
              <br />
              <strong className="text-slate-900 dark:text-white">
                {t("settings.darkMode")}
              </strong>{" "}
              — {t("settings.darkDesc")}
              <br />
              <strong className="text-slate-900 dark:text-white">
                System
              </strong>{" "}
              — {t("settings.systemDesc")}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AppearanceTabPanel;
