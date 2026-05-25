import React from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '../../ui/badge';
import { Target, Check } from '@phosphor-icons/react';

/**
 * ActionPlanView - Displays the structured action plan with phases and tasks
 */
export const ActionPlanView = ({ actionPlan, onTaskToggle, canEdit, members }) => {
  const { t } = useTranslation();

  if (!actionPlan || !actionPlan.phases?.length) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
        <Target size={48} className="mx-auto text-slate-300 mb-4" />
        <h3 className="font-semibold text-slate-700">{t('councilRooms.actionPlan.noActionPlan')}</h3>
        <p className="text-sm text-slate-500 mt-1">
          {t('councilRooms.actionPlan.noActionPlanDesc')}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="bg-slate-50 rounded-lg p-4 flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-slate-900">{actionPlan.template_name}</h3>
          <p className="text-sm text-slate-500">{actionPlan.phases.length} {t('councilRooms.actionPlan.phases')}</p>
        </div>
      </div>
      
      <div className="space-y-4">
        {actionPlan.phases.map((phase, phaseIndex) => (
          <div key={phase.id} className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className={`p-4 flex items-center justify-between ${
              phase.status === 'completed' ? 'bg-green-50' : 
              phase.status === 'in_progress' ? 'bg-blue-50' : 'bg-slate-50'
            }`}>
              <div className="flex items-center gap-3">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                  phase.status === 'completed' ? 'bg-green-500 text-white' :
                  phase.status === 'in_progress' ? 'bg-blue-500 text-white' : 'bg-slate-300 text-white'
                }`}>
                  {phase.status === 'completed' ? <Check size={16} /> : phaseIndex + 1}
                </div>
                <div>
                  <h4 className="font-semibold text-slate-900">{phase.name}</h4>
                  <p className="text-xs text-slate-500">{t('councilRooms.actionPlan.days', { count: phase.duration_days })}</p>
                </div>
              </div>
              <Badge className={
                phase.status === 'completed' ? 'bg-green-100 text-green-700' :
                phase.status === 'in_progress' ? 'bg-blue-100 text-blue-700' : 'bg-slate-100 text-slate-600'
              }>
                {phase.status.replace('_', ' ')}
              </Badge>
            </div>
            
            <div className="p-4 space-y-2">
              {phase.tasks?.map((task) => {
                const assignee = members?.find(m => m.id === task.assigned_to);
                return (
                  <div 
                    key={task.id}
                    className="flex items-center gap-3 p-2 rounded-lg hover:bg-slate-50 group"
                  >
                    <button
                      onClick={() => canEdit && onTaskToggle(phaseIndex, task.id, !task.completed)}
                      disabled={!canEdit}
                      className={`w-5 h-5 rounded-full border-2 flex items-center justify-center transition-colors ${
                        task.completed 
                          ? 'bg-green-500 border-green-500 text-white' 
                          : 'border-slate-300 hover:border-green-400'
                      }`}
                    >
                      {task.completed && <Check size={12} />}
                    </button>
                    <span className={`flex-1 text-sm ${task.completed ? 'text-slate-400 line-through' : 'text-slate-700'}`}>
                      {task.title}
                    </span>
                    {assignee && (
                      <span className="text-xs text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                        {assignee.full_name}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ActionPlanView;
