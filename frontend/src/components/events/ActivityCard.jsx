import React from 'react';
import { format, parseISO } from 'date-fns';
import { useTranslation } from 'react-i18next';
import { Clock, MapPin, Users, Pencil, Trash, User, Download } from '@phosphor-icons/react';
import { Card } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { useAuth } from '../../context/AuthContext';

export function ActivityCard({ activity, onEdit, onDelete, isOrganizer }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const startTime = format(parseISO(activity.starts_at), 'HH:mm');
  const endTime = format(parseISO(activity.ends_at), 'HH:mm');

  const getActivityTypeIcon = (type) => {
    const icons = {
      discussion: '💬',
      exercise: '🏋️',
      'Q&A': '❓',
      networking: '🤝',
      presentation: '📊'
    };
    return icons[type] || '📝';
  };

  return (
    <Card className="p-4">
      <div className="flex gap-4">
        <div className="flex-shrink-0 w-20 text-center">
          <div className="text-xl font-bold text-slate-700">
            {startTime}
          </div>
          <div className="text-sm text-slate-500">
            {endTime}
          </div>
        </div>
        <div className="flex-grow">
          <div className="flex items-start justify-between">
            <div>
              <h4 className="font-semibold text-slate-900 flex items-center gap-2">
                {getActivityTypeIcon(activity.activity_type)}
                {activity.title}
              </h4>
              {activity.description && (
                <p className="text-sm text-slate-600 mt-1">{activity.description}</p>
              )}
            </div>
            {isOrganizer && (
              <div className="flex gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onEdit?.(activity)}
                  title={t('events.schedule.activity.edit')}
                >
                  <Pencil size={14} />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onDelete?.(activity.id)}
                  className="text-red-600 hover:text-red-700"
                  title={t('events.schedule.activity.delete')}
                >
                  <Trash size={14} />
                </Button>
              </div>
            )}
          </div>
          <div className="flex items-center gap-4 mt-2 text-sm text-slate-500">
            {activity.location && (
              <span className="flex items-center gap-1">
                <MapPin size={14} />
                {activity.location}
              </span>
            )}
            {activity.facilitator_id && (
              <span className="flex items-center gap-1">
                <User size={14} />
                {t('events.schedule.activity.facilitator')}
              </span>
            )}
            {activity.materials_needed && activity.materials_needed.length > 0 && (
              <span className="flex items-center gap-1">
                📦 {t('events.schedule.activity.materialsCount', { count: activity.materials_needed.length })}
              </span>
            )}
          </div>
          {activity.outcome_expected && (
            <div className="mt-2 text-xs text-green-600">
              {t('events.schedule.activity.expectedOutcome', { outcome: activity.outcome_expected })}
            </div>
          )}
          <div className="flex items-center gap-2 mt-2">
            <Badge variant="secondary" className="capitalize">
              {activity.activity_type?.replace('_', ' ') || t('events.schedule.activity.title')}
            </Badge>
          </div>
          
          {/* Export button for attendees */}
          {!isOrganizer && (
            <div className="mt-3 pt-3 border-t border-slate-100">
              <Button
                variant="ghost"
                size="sm"
                className="text-slate-600 hover:text-slate-800"
                onClick={async (e) => {
                  e.stopPropagation();
                  try {
                    const response = await eventsAPI.exportScheduleICS(activity.event_id || activity.id);
                    const blob = new Blob([response.data], { type: 'text/calendar' });
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `activity-${activity.id}.ics`;
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                    toast.success(t('events.schedule.export.success'));
                  } catch (error) {
                    toast.error(t('events.schedule.export.error'));
                  }
                }}
              >
                <Download size={14} className="mr-1" />
                {t('events.schedule.export.singleActivity')}
              </Button>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}
