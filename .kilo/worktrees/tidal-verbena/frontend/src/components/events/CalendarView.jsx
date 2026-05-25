import React from 'react';
import { useTranslation } from 'react-i18next';
import { format, isSameMonth, isSameDay, isToday, addMonths, subMonths, startOfMonth, endOfMonth, eachDayOfInterval, parseISO } from 'date-fns';
import { CaretLeft, CaretRight } from '@phosphor-icons/react';
import { Button } from '../ui/button';
import { cn } from '../../lib/utils';

export function CalendarView({ events = [], onDateClick, selectedDate }) {
  const { t } = useTranslation();
  const [currentMonth, setCurrentMonth] = React.useState(new Date());

  const monthStart = startOfMonth(currentMonth);
  const monthEnd = endOfMonth(currentMonth);
  const monthDays = eachDayOfInterval({ start: monthStart, end: monthEnd });

  const getEventsForDay = (day) => {
    return events.filter(event => {
      const eventDate = parseISO(event.starts_at);
      return isSameDay(eventDate, day);
    });
  };

  // Localized day names for calendar header
  const dayNames = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'].map(day => 
    t(`common.days.${day}`)
  );

  return (
    <div className="calendar-view">
      <div className="flex items-center justify-between mb-4">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setCurrentMonth(subMonths(currentMonth, 1))}
        >
          <CaretLeft size={20} />
        </Button>
        <h3 className="font-semibold text-lg">
          {format(currentMonth, 'MMMM yyyy')}
        </h3>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setCurrentMonth(addMonths(currentMonth, 1))}
        >
          <CaretRight size={20} />
        </Button>
      </div>

      <div className="grid grid-cols-7 gap-1">
        {dayNames.map(day => (
          <div key={day} className="text-center text-xs font-medium text-slate-500 py-2">
            {day}
          </div>
        ))}
        {monthDays.map((day, idx) => {
          const dayEvents = getEventsForDay(day);
          const isSelected = selectedDate && isSameDay(day, selectedDate);
          const isCurrentMonth = isSameMonth(day, currentMonth);
          const isTodayDate = isToday(day);

          return (
            <div
              key={idx}
              className={cn(
                "min-h-[80px] p-1 border rounded cursor-pointer transition-colors",
                isSelected ? "bg-blue-50 border-blue-300" : "border-slate-200",
                isTodayDate && !isSelected && "bg-amber-50",
                !isCurrentMonth && "opacity-40"
              )}
              onClick={() => onDateClick && onDateClick(day)}
            >
              <div className={cn(
                "text-xs font-medium mb-1",
                isTodayDate ? "text-blue-600 font-bold" : "text-slate-700"
              )}>
                {format(day, 'd')}
              </div>
              <div className="space-y-1">
                {dayEvents.slice(0, 2).map((event, i) => (
                  <div
                    key={i}
                    className="text-xs truncate rounded px-1"
                    style={{
                      backgroundColor: event.color_code ? `${event.color_code}20` : 'var(--gcn-brand-primary)20',
                      color: event.color_code || 'var(--gcn-brand-primary)'
                    }}
                  >
                    {format(parseISO(event.starts_at), 'HH:mm')} {event.title}
                  </div>
                ))}
                {dayEvents.length > 2 && (
                  <div className="text-xs text-slate-500 pl-1">
                    +{dayEvents.length - 2} more
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
