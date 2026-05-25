import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Calendar, Clock, MapPin, Video, Users, X, Download } from '@phosphor-icons/react';
import { CalendarView } from './CalendarView';
import { AgendaListView } from './AgendaListView';
import { SessionCard } from './SessionCard';
import { eventsAPI } from '../../lib/api';
import { Card } from '../ui/card';
import { Button } from '../ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { toast } from 'sonner';

export function EventScheduleViewer({ event, schedule, onSessionClick }) {
  const { t } = useTranslation();
  const [viewMode, setViewMode] = useState('agenda'); // 'agenda' or 'calendar'
  const [selectedDate, setSelectedDate] = useState(null);

  if (!event || !schedule) return null;

  const isPublished = schedule.schedule_published;
  const sessions = schedule.sessions || [];
  const activities = schedule.activities || [];

  // Combine sessions and activities for calendar view
  const calendarEvents = [
    ...sessions.map(s => ({
      id: s.id,
      title: s.title,
      starts_at: s.starts_at,
      ends_at: s.ends_at,
      color_code: s.color_code
    })),
    ...activities.map(a => ({
      id: a.id,
      title: a.title,
      starts_at: a.starts_at,
      ends_at: a.ends_at,
      color_code: a.color_code
    }))
  ];

  const handleDateClick = (date) => {
    setSelectedDate(date);
  };

  if (!isPublished) {
     return (
       <div className="text-center py-12">
         <Calendar size={48} className="mx-auto mb-3 text-slate-400" />
         <h3 className="text-lg font-semibold text-slate-700 mb-2">
           {t('events.schedule.notPublished')}
         </h3>
         <p className="text-slate-500">
           {t('events.schedule.notPublishedDesc')}
         </p>
       </div>
     );
   }

   return (
     <div className="event-schedule-viewer">
       <Tabs value={viewMode} onValueChange={setViewMode} className="w-full">
         <div className="flex items-center justify-between mb-4">
           <TabsList>
             <TabsTrigger value="agenda" className="flex items-center gap-2">
               <Clock size={16} />
               {t('events.schedule.agenda.title')}
             </TabsTrigger>
             <TabsTrigger value="calendar" className="flex items-center gap-2">
               <Calendar size={16} />
               {t('events.schedule.calendar.month')}
             </TabsTrigger>
           </TabsList>
           <Button
             variant="outline"
             size="sm"
             onClick={async () => {
               try {
                 const response = await eventsAPI.exportScheduleICS(event.id);
                 const blob = new Blob([response.data], { type: 'text/calendar' });
                 const url = window.URL.createObjectURL(blob);
                 const a = document.createElement('a');
                 a.href = url;
                 a.download = `event-${event.id}-schedule.ics`;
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
             <Download size={16} className="mr-2" />
             {t('events.schedule.export.button')}
           </Button>
         </div>

        <TabsContent value="agenda" className="mt-0">
          <AgendaListView
            sessions={sessions}
            activities={activities}
            event={event}
            onSessionClick={onSessionClick}
          />
        </TabsContent>

        <TabsContent value="calendar" className="mt-0">
          <Card className="p-4">
            <CalendarView
              events={calendarEvents}
              onDateClick={handleDateClick}
              selectedDate={selectedDate}
            />
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
