import React from 'react';
import { useTranslation } from 'react-i18next';
import { SECTORS } from '../../lib/utils';

export const SectorBadge = ({ sector, size = 'default', showName = false }) => {
  const { t } = useTranslation();
  const sectorKey = sector || 'null';
  const sectorInfo = SECTORS[sectorKey] || { name: 'Unknown', color: '#6B7280', shortName: 'Unknown' };
  
  const sizeClasses = {
    small: 'px-1.5 py-0.5 text-[10px]',
    default: 'px-2.5 py-1 text-xs',
    large: 'px-3 py-1.5 text-sm'
  };

  const translatedName = t(`sectors.${sectorKey}.name`, { defaultValue: sectorInfo.name });
  const translatedShortName = t(`sectors.${sectorKey}.shortName`, { defaultValue: sectorInfo.shortName });

  return (
    <span 
      className={`sector-badge sector-${sector} ${sizeClasses[size]}`}
      data-testid={`sector-badge-${sector}`}
      title={translatedName}
    >
      {showName ? translatedShortName : sector}
    </span>
  );
};

export const SectorSelector = ({ value, onChange, className = '' }) => {
  const { t } = useTranslation();
  return (
    <div className={`grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 ${className}`}>
      {Object.entries(SECTORS).map(([key, info]) => (
        <button
          key={key}
          type="button"
          onClick={() => onChange(key)}
          data-testid={`sector-select-${key}`}
          className={`p-3 rounded-xl border-2 transition-all duration-200 text-left hover:shadow-md ${
            value === key
              ? 'border-[var(--gcn-gold-accent)] bg-amber-50 shadow-md'
              : 'border-slate-200 hover:border-slate-300 bg-white'
          }`}
        >
          <div className="flex items-center gap-2">
            <span 
              className="w-8 h-8 rounded-lg flex items-center justify-center text-white font-bold text-sm flex-shrink-0"
              style={{ backgroundColor: info.color }}
            >
              {key}
            </span>
            <div className="min-w-0">
              <div className="font-medium text-slate-900 text-sm truncate">{t(`sectors.${key}.shortName`, { defaultValue: info.shortName })}</div>
              <div className="text-xs text-slate-500 truncate">{t(`sectors.${key}.name`, { defaultValue: info.name })}</div>
            </div>
          </div>
        </button>
      ))}
    </div>
  );
};
