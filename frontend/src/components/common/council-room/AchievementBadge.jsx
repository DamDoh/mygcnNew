import React from 'react';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';

const AchievementBadge = ({ 
  achievement, 
  size = 'md',
  showProgress = false,
  onClick 
}) => {
  const { 
    id, 
    name, 
    icon = '🏆', 
    tier = 'bronze', 
    points = 0,
    progress = 0, 
    target = 0, 
    completed = false,
    description = ''
  } = achievement;

  const tierColors = {
    bronze: {
      bg: 'bg-amber-100',
      border: 'border-amber-300',
      text: 'text-amber-800',
      glow: 'shadow-amber-200'
    },
    silver: {
      bg: 'bg-slate-100',
      border: 'border-slate-300',
      text: 'text-slate-800',
      glow: 'shadow-slate-200'
    },
    gold: {
      bg: 'bg-yellow-100',
      border: 'border-yellow-300',
      text: 'text-yellow-800',
      glow: 'shadow-yellow-200'
    }
  };

  const colors = tierColors[tier] || tierColors.bronze;

  const sizes = {
    sm: 'w-8 h-8 text-sm',
    md: 'w-12 h-12 text-lg',
    lg: 'w-16 h-16 text-2xl',
    xl: 'w-20 h-20 text-3xl'
  };

  const percentage = target > 0 ? Math.min(100, Math.round((progress / target) * 100)) : 0;

  const badgeContent = (
    <div 
      className={`
        ${sizes[size]} 
        ${colors.bg} 
        ${colors.border}
        ${completed ? 'border-2' : 'border'}
        rounded-full flex items-center justify-center
        ${colors.glow} shadow-lg
        ${completed ? 'opacity-100' : 'opacity-70'}
        ${onClick ? 'cursor-pointer hover:scale-110 transition-transform' : ''}
        relative
      `}
      onClick={onClick}
    >
      {/* Icon */}
      <span className="relative z-10">{icon}</span>
      
      {/* Completed checkmark overlay */}
      {completed && (
        <div className="absolute -top-1 -right-1 w-4 h-4 bg-green-500 rounded-full flex items-center justify-center">
          <span className="text-white text-xs">✓</span>
        </div>
      )}

      {/* Progress ring for incomplete achievements */}
      {!completed && showProgress && target > 0 && (
        <svg className="absolute inset-0 w-full h-full -rotate-90">
          <circle
            cx="50%"
            cy="50%"
            r="45%"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeDasharray={`${percentage * 2.83} 283`}
            className="text-slate-300"
          />
        </svg>
      )}
    </div>
  );

  if (description || showProgress) {
    return (
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            {badgeContent}
          </TooltipTrigger>
          <TooltipContent className="bg-slate-800 text-white p-3 rounded-lg shadow-xl">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-lg">{icon}</span>
                <span className="font-semibold">{name}</span>
                {completed && <span className="text-green-400 text-xs">✓</span>}
              </div>
              {description && (
                <p className="text-slate-300 text-xs">{description}</p>
              )}
              <div className="flex items-center justify-between text-xs">
                <span className={`uppercase font-medium ${colors.text}`}>{tier}</span>
                <span className="text-yellow-400">+{points} pts</span>
              </div>
              {!completed && showProgress && target > 0 && (
                <div className="mt-1">
                  <div className="flex justify-between text-xs text-slate-400">
                    <span>{t('common.progress')}</span>
                    <span>{progress}/{target}</span>
                  </div>
                  <div className="h-1 bg-slate-600 rounded-full mt-1 overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-blue-500 to-purple-500"
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              )}
            </div>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    );
  }

  return badgeContent;
};

export default AchievementBadge;