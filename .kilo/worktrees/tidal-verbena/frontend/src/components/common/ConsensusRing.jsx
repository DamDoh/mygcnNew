import React, { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import { SECTORS } from '../../lib/utils';

export const ConsensusRing = React.memo(({
  consensusScore = 0,
  votes = { agree: 0, disagree: 0, abstain: 0 },
  sectorVotes = {},
  threshold = 70,
  size = 'default'
}) => {
  const { t } = useTranslation();
  
  // Memoize data to prevent recalculation on every render
  const data = useMemo(() => [
    { name: t('common.agree'), value: votes.agree || 0, color: 'hsl(142 76% 50%)' },
    { name: t('common.disagree'), value: votes.disagree || 0, color: 'hsl(0 91% 60%)' },
    { name: t('common.abstain'), value: votes.abstain || 0, color: 'hsl(0 0% 60%)' },
  ], [votes.agree, votes.disagree, votes.abstain, t]);

  const total = data.reduce((sum, item) => sum + item.value, 0);
  const hasData = total > 0;
  
  const sizeConfig = {
    small: { width: 100, height: 100, innerRadius: 25, outerRadius: 40 },
    default: { width: 160, height: 160, innerRadius: 45, outerRadius: 65 },
    large: { width: 220, height: 220, innerRadius: 65, outerRadius: 90 }
  };

  const config = sizeConfig[size];
  const meetsThreshold = consensusScore >= threshold;

  return (
    <div className="flex flex-col items-center" data-testid="consensus-ring">
      <div className="relative consensus-ring" style={{ width: config.width, height: config.height }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={hasData ? data : [{ name: t('common.noVotes'), value: 1, color: 'hsl(0 0% 30%)' }]}
              cx="50%"
              cy="50%"
              innerRadius={config.innerRadius}
              outerRadius={config.outerRadius}
              dataKey="value"
              startAngle={90}
              endAngle={-270}
              stroke="none"
              isAnimationActive={false}  // SSR-safe: disable animation
            >
              {(hasData ? data : [{ color: 'hsl(0 0% 30%)' }]).map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip 
              formatter={(value, name) => [`${value} votes`, name]}
              contentStyle={{ 
                fontFamily: "'IBM Plex Mono', monospace",
                fontSize: '12px',
                border: '1px solid hsl(var(--border))',
                borderRadius: '4px'
              }}
            />
          </PieChart>
        </ResponsiveContainer>
        
        {/* Center score */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span 
            className={`font-mono font-bold ${
              size === 'small' ? 'text-lg' : size === 'large' ? 'text-3xl' : 'text-2xl'
            } ${meetsThreshold ? 'text-green-600' : 'text-slate-700'}`}
          >
            {Math.round(consensusScore)}%
          </span>
          {size !== 'small' && (
            <span className="text-xs text-slate-500 uppercase tracking-wider">Consensus</span>
          )}
        </div>
      </div>

      {/* Threshold indicator */}
      <div className="mt-3 text-center">
        <p className={`text-xs font-medium ${meetsThreshold ? 'text-green-600' : 'text-slate-500'}`}>
          {meetsThreshold ? 'Threshold Met' : `${threshold}% threshold required`}
        </p>
      </div>

      {/* Vote breakdown */}
      {hasData && size !== 'small' && (
        <div className="mt-4 flex gap-4 text-xs">
          {data.map((item) => (
            <div key={item.name} className="flex items-center gap-1.5">
              <span 
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: item.color }}
              />
              <span className="text-slate-600">{item.name}</span>
              <span className="font-mono font-medium">{item.value}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
});

ConsensusRing.displayName = 'ConsensusRing';

export const SectorVoteBreakdown = React.memo(({ sectorVotes = {} }) => {
  const { t } = useTranslation();
  const sectorsWithVotes = Object.entries(sectorVotes).filter(
    ([_, votes]) => (votes.agree || 0) + (votes.disagree || 0) + (votes.abstain || 0) > 0
  );

  if (sectorsWithVotes.length === 0) return null;

  return (
    <div className="mt-6" data-testid="sector-vote-breakdown">
      <h4 className="text-sm font-semibold text-slate-700 mb-3">Votes by Sector</h4>
      <div className="space-y-2">
        {sectorsWithVotes.map(([sector, votes]) => {
          const total = (votes.agree || 0) + (votes.disagree || 0);
          const agreePercent = total > 0 ? (votes.agree / total) * 100 : 0;
          
          return (
            <div key={sector} className="flex items-center gap-3">
              <span 
                className={`sector-badge sector-${sector} w-20`}
              >
                {t(`sectors.${sector}.shortName`, { defaultValue: SECTORS[sector]?.shortName || sector })}
              </span>
              <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-green-500 transition-all duration-300"
                  style={{ width: `${agreePercent}%` }}
                />
              </div>
              <span className="font-mono text-xs text-slate-500 w-12 text-right">
                {Math.round(agreePercent)}%
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
});

SectorVoteBreakdown.displayName = 'SectorVoteBreakdown';
