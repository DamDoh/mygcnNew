import React from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../../ui/button';
import { Badge } from '../../ui/badge';
import {
  Plus,
  Scales,
  ThumbsUp,
  ThumbsDown,
  Minus
} from '@phosphor-icons/react';

/**
 * DecisionCard - Renders a single decision with voting options
 */
const DecisionCard = ({ decision, onVote, currentUserId, resolved }) => {
  const { t } = useTranslation();
  const userVote = decision.votes?.find(v => v.user_id === currentUserId);
  const voteCounts = decision.options?.reduce((acc, opt) => {
    acc[opt] = decision.votes?.filter(v => v.choice === opt).length || 0;
    return acc;
  }, {});
  const totalVotes = decision.votes?.length || 0;

  return (
    <div className={`bg-white rounded-xl border ${resolved ? 'border-slate-200' : 'border-blue-200'} p-4`}>
      <div className="flex items-start justify-between mb-3">
        <div>
          <h4 className="font-semibold text-slate-900">{decision.title}</h4>
          {decision.description && (
            <p className="text-sm text-slate-500 mt-1">{decision.description}</p>
          )}
        </div>
        {resolved && decision.result && (
          <Badge className="bg-green-100 text-green-700">
            {t('councilRooms.decisionItems.result')}: {decision.result}
          </Badge>
        )}
      </div>
      
      {!resolved && (
        <div className="flex flex-wrap gap-2 mt-3">
          {decision.options?.map(option => (
            <Button
              key={option}
              variant={userVote?.choice === option ? 'default' : 'outline'}
              size="sm"
              onClick={() => onVote(decision.id, option)}
              className={userVote?.choice === option ? 'bg-[var(--gcn-brand-primary)]' : ''}
            >
              {option === 'Approve' && <ThumbsUp size={14} className="mr-1" />}
              {option === 'Reject' && <ThumbsDown size={14} className="mr-1" />}
              {option === 'Abstain' && <Minus size={14} className="mr-1" />}
              {option} ({voteCounts[option] || 0})
            </Button>
          ))}
        </div>
      )}
      
      {totalVotes > 0 && (
        <p className="text-xs text-slate-400 mt-3">
          {t('councilRooms.decisionItems.votesRecorded', { count: totalVotes })}
        </p>
      )}
    </div>
  );
};

/**
 * DecisionsView - Displays all decisions with voting interface
 */
export const DecisionsView = ({ decisions, onVote, canCreate, onCreateNew, currentUserId }) => {
  const { t } = useTranslation();
  const openDecisions = decisions.filter(d => d.status === 'open');
  const resolvedDecisions = decisions.filter(d => d.status === 'resolved');

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900">{t('councilRooms.decisionItems.title')}</h3>
        {canCreate && (
          <Button onClick={onCreateNew} className="btn-primary" size="sm">
            <Plus size={16} className="mr-1" /> {t('councilRooms.decisionItems.newDecision')}
          </Button>
        )}
      </div>
      
      {decisions.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
          <Scales size={48} className="mx-auto text-slate-300 mb-4" />
          <h3 className="font-semibold text-slate-700">{t('councilRooms.decisionItems.noDecisions')}</h3>
          <p className="text-sm text-slate-500 mt-1">
            {t('councilRooms.decisionItems.noDecisionsDesc')}
          </p>
        </div>
      ) : (
        <>
          {openDecisions.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-slate-500 mb-3">{t('councilRooms.decisionItems.openForVoting')}</h4>
              <div className="space-y-3">
                {openDecisions.map(decision => (
                  <DecisionCard
                    key={decision.id}
                    decision={decision}
                    onVote={onVote}
                    currentUserId={currentUserId}
                  />
                ))}
              </div>
            </div>
          )}

          {resolvedDecisions.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-slate-500 mb-3">{t('councilRooms.decisionItems.resolved')}</h4>
              <div className="space-y-3">
                {resolvedDecisions.map(decision => (
                  <DecisionCard 
                    key={decision.id}
                    decision={decision}
                    resolved
                  />
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export { DecisionCard };
export default DecisionsView;
