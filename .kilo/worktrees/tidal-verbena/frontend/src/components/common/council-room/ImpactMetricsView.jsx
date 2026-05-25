import React from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../../ui/button';
import { SectorBadge } from '../SectorBadge';
import {
  Users,
  CheckCircle,
  Scales,
  Target,
  Lightning,
  Pencil
} from '@phosphor-icons/react';

/**
 * ImpactMetricsView - Displays room impact metrics and statistics
 */
export const ImpactMetricsView = ({ metrics, canEdit, onEdit }) => {
  const { t } = useTranslation();
  if (!metrics) return null;

  const mainMetrics = [
    { label: t('councilRooms.impact.peopleReached'), value: metrics.people_reached || 0, icon: Users, color: 'text-blue-600 bg-blue-100' },
    { label: t('councilRooms.impact.tasksCompleted'), value: metrics.tasks_completed || 0, icon: CheckCircle, color: 'text-green-600 bg-green-100' },
    { label: t('councilRooms.impact.decisionsMade'), value: metrics.decisions_made || 0, icon: Scales, color: 'text-purple-600 bg-purple-100' },
    { label: t('councilRooms.impact.milestonesAchieved'), value: metrics.milestones_achieved || 0, icon: Target, color: 'text-amber-600 bg-amber-100' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900">{t('councilRooms.impact.title')}</h3>
        {canEdit && (
          <Button variant="outline" size="sm" onClick={onEdit}>
            <Pencil size={16} className="mr-2" />
            {t('councilRooms.impact.editMetrics')}
          </Button>
        )}
      </div>
      
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {mainMetrics.map((metric) => (
          <div key={`metric-${metric.label}`} className="bg-white rounded-xl border border-slate-200 p-4">
            <div className={`w-10 h-10 rounded-lg ${metric.color} flex items-center justify-center mb-3`}>
              <metric.icon size={20} />
            </div>
            <p className="text-2xl font-bold text-slate-900">{metric.value.toLocaleString()}</p>
            <p className="text-sm text-slate-500">{metric.label}</p>
          </div>
        ))}
      </div>
      
      {metrics.funds_mobilized > 0 && (
        <div className="bg-gradient-to-r from-amber-50 to-amber-100 rounded-xl p-4 border border-amber-200">
          <div className="flex items-center gap-3">
            <Lightning size={24} className="text-amber-600" />
            <div>
              <p className="text-2xl font-bold text-amber-800">
                ${metrics.funds_mobilized.toLocaleString()}
              </p>
              <p className="text-sm text-amber-600">{t('councilRooms.impact.fundsMobilized')}</p>
            </div>
          </div>
        </div>
      )}
      
      {metrics.sectors_engaged?.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h4 className="font-medium text-slate-700 mb-3">{t('councilRooms.impact.sectorsEngaged')}</h4>
          <div className="flex flex-wrap gap-2">
            {metrics.sectors_engaged.map(sector => (
              <SectorBadge key={sector} sector={sector} />
            ))}
          </div>
        </div>
      )}
      
      {metrics.custom_metrics?.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h4 className="font-medium text-slate-700 mb-3">{t('councilRooms.impact.customMetrics')}</h4>
          <div className="space-y-2">
            {metrics.custom_metrics.map((metric) => (
              <div key={`custom-${metric.name}`} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                <span className="text-slate-600">{metric.name}</span>
                <span className="font-semibold text-slate-900">
                  {metric.value} {metric.unit}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ImpactMetricsView;
