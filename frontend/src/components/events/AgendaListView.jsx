import React from 'react';
import { useTranslation } from 'react-i18next';
import { format, parseISO, isAfter, isBefore, isSameDay } from 'date-fns';
import { Clock, MapPin, Users, Video } from '@phosphor-icons/react';
import { Card } from '../ui/card';
import { Badge } from '../ui/badge';
import { Button } from '../ui/button';

export function AgendaListView({ sessions = [], activities = [], event, onSessionClick, onActivityClick }) {
  const { t } = useTranslation();
  // Combine and sort all scheduled items by start time
  const allItems = [
    ...sessions.map(s => ({ ...s, type: 'session' })),
    ...activities.map(a => ({ ...a, type: 'activity' }))
  ].sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at));

  const groupByDate = (items) => {
    return items.reduce((groups, item) => {
      const date = format(parseISO(item.starts_at), 'yyyy-MM-dd');
      if (!groups[date]) groups[date] = [];
      groups[date].push(item);
      return groups;
    }, {});
  };

  const groupedItems = groupByDate(allItems);

  const getSessionTypeIcon = (sessionType) => {
    const icons = {
      presentation: '📊',
      workshop: '🛠️',
      panel: '🎤',
      breakout: '👥',
      networking: '🤝'
    };
    return icons[sessionType] || '📅';
  };

  const getActivityTypeIcon = (activityType) => {
    const icons = {
      discussion: '💬',
      exercise: '🏋️',
      'Q&A': '❓',
      networking: '🤝',
      presentation: '📊'
    };
    return icons[activityType] || '📝';
  };

   return (
     <div className="agenda-list-view space-y-6">
       {Object.keys(groupedItems).length === 0 && (
         <div className="text-center py-12 text-slate-500">
           <Clock size={48} className="mx-auto mb-3 opacity-50" />
           <p>{t('events.schedule.empty')}</p>
         </div>
       )}

      {Object.entries(groupedItems).map(([date, items]) => (
        <div key={date} className="agenda-day">
          <h3 className="font-semibold text-lg mb-3 text-slate-800">
            {format(parseISO(date), 'EEEE, MMMM d, yyyy')}
          </h3>
          <div className="space-y-3">
            {items.map((item, index) => {
              const startTime = format(parseISO(item.starts_at), 'HH:mm');
              const endTime = format(parseISO(item.ends_at), 'HH:mm');
              const isSession = item.type === 'session';
              const title = item.title;
              const description = item.description;
              const location = item.location;
              const sessionType = item.session_type;
              const activityType = item.activity_type;

              return (
                <Card
                  key={item.id}
                  className="p-4 hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => isSession ? onSessionClick?.(item) : onActivityClick?.(item)}
                >
                  <div className="flex gap-4">
                    <div className="flex-shrink-0 w-16 text-center">
                      <div className="text-lg font-bold text-slate-700">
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
                            {isSession ? getSessionTypeIcon(sessionType) : getActivityTypeIcon(activityType)}
                            {title}
                          </h4>
                          {description && (
                            <p className="text-sm text-slate-600 mt-1">{description}</p>
                          )}
                        </div>
                        {isSession && (
                          <Badge variant="outline" className="capitalize">
                            {sessionType.replace('_', ' ')}
                          </Badge>
                        )}
                      </div>
                      <div className="flex items-center gap-4 mt-2 text-sm text-slate-500">
                        {location && (
                          <span className="flex items-center gap-1">
                            <MapPin size={14} />
                            {location}
                          </span>
                        )}
                        {event?.format === 'virtual' && !location && (
                          <span className="flex items-center gap-1">
                            <Video size={14} />
                            Virtual
                          </span>
                        )}
                        {isSession && item.speakers && item.speakers.length > 0 && (
                          <span className="flex items-center gap-1">
                            <Users size={14} />
                            {item.speakers.length} speaker{item.speakers.length > 1 ? 's' : ''}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
