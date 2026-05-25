import React from 'react';
import { useTheme } from '../../context/ThemeContext';
import { Sun, Moon, Desktop } from '@phosphor-icons/react';

const ThemeToggle = ({ variant = 'button', size = 'icon' }) => {
  const { theme, setThemeMode, resolvedTheme } = useTheme();

  if (variant === 'dropdown') {
    return (
      <div className="flex items-center gap-1 p-1 rounded-xl bg-black/5 dark:bg-white/5 border border-black/[0.06] dark:border-white/[0.06]" data-testid="theme-toggle-group">
        {[
          { value: 'light', icon: Sun, label: 'Light' },
          { value: 'system', icon: Desktop, label: 'System' },
          { value: 'dark', icon: Moon, label: 'Dark' },
        ].map(({ value, icon: Icon, label }) => (
          <button
            key={value}
            onClick={() => setThemeMode(value)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              theme === value
                ? 'bg-white dark:bg-white/15 text-slate-900 dark:text-white shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
            }`}
            data-testid={`theme-${value}`}
            title={label}
          >
            <Icon size={14} weight={theme === value ? 'fill' : 'regular'} />
            <span className="hidden sm:inline">{label}</span>
          </button>
        ))}
      </div>
    );
  }

  // Simple icon toggle for nav bar - cycles: dark -> light -> system -> dark
  const nextTheme = () => {
    if (theme === 'dark') setThemeMode('light');
    else if (theme === 'light') setThemeMode('system');
    else setThemeMode('dark');
  };

  const CurrentIcon = resolvedTheme === 'dark' ? Moon : Sun;
  const label = theme === 'system' ? 'System' : resolvedTheme === 'dark' ? 'Dark' : 'Light';

  return (
    <button
      onClick={nextTheme}
      className="relative flex items-center justify-center w-9 h-9 rounded-xl bg-black/5 dark:bg-white/5 border border-black/[0.06] dark:border-white/[0.06] text-slate-600 dark:text-slate-300 hover:bg-black/10 dark:hover:bg-white/10 transition-all"
      data-testid="theme-toggle-btn"
      title={`Theme: ${label}`}
    >
      <CurrentIcon size={18} weight={theme === 'system' ? 'duotone' : 'fill'} />
      {theme === 'system' && (
        <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full bg-amber-500 flex items-center justify-center">
          <Desktop size={7} className="text-white" weight="bold" />
        </span>
      )}
    </button>
  );
};

export default ThemeToggle;
