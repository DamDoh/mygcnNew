import React from 'react';
import { getTrustTier } from '../../lib/utils';
import { Trophy, Star, Medal, Crown } from '@phosphor-icons/react';

export const TrustScoreBadge = ({ score, showScore = true, size = 'default' }) => {
  const { tier, label, color } = getTrustTier(score);
  
  const icons = {
    bronze: Star,
    silver: Medal,
    gold: Trophy,
    council: Crown
  };
  
  const Icon = icons[tier];
  
  const sizeClasses = {
    small: 'px-2 py-0.5 text-[10px] gap-1',
    default: 'px-2.5 py-1 text-xs gap-1.5',
    large: 'px-3 py-1.5 text-sm gap-2'
  };
  
  const iconSizes = {
    small: 12,
    default: 14,
    large: 18
  };

  return (
    <span 
      className={`trust-score inline-flex items-center font-medium ${color} ${sizeClasses[size]}`}
      data-testid="trust-score-badge"
    >
      <Icon size={iconSizes[size]} weight="duotone" />
      <span>{label}</span>
      {showScore && <span className="opacity-70">({score})</span>}
    </span>
  );
};

export const TrustScoreDisplay = ({ score }) => {
  const { tier, label } = getTrustTier(score);
  const progress = Math.min(score / 500 * 100, 100);
  
  const nextTierThreshold = score < 100 ? 100 : score < 200 ? 200 : score < 500 ? 500 : null;
  const pointsToNext = nextTierThreshold ? nextTierThreshold - score : 0;

  return (
    <div className="p-4 bg-white border border-slate-200" data-testid="trust-score-display">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-slate-600">Trust Score</span>
        <TrustScoreBadge score={score} />
      </div>
      
      <div className="relative h-2 bg-slate-100 rounded-full overflow-hidden">
        <div 
          className="absolute inset-y-0 left-0 bg-gradient-to-r from-amber-400 to-yellow-500 transition-all duration-500"
          style={{ width: `${progress}%` }}
        />
      </div>
      
      {nextTierThreshold && (
        <p className="mt-2 text-xs text-slate-500">
          {pointsToNext} points to reach {getTrustTier(nextTierThreshold).label} tier
        </p>
      )}
    </div>
  );
};
