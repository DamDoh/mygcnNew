import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Navigation } from '../common/Navigation';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Switch } from '../ui/switch';
import { toast } from 'sonner';
import { useTranslation } from 'react-i18next';
import api from '../../lib/api';
import {
  CalendarBlank,
  CalendarCheck,
  ChartPieSlice,
  ArrowRight,
  Lightning,
  Users,
  Crown,
  Circle,
  CheckCircle,
  CaretLeft,
  CaretRight,
  Info,
  Bell,
  Clock
} from '@phosphor-icons/react';

const ImpactCalendarPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [calendarData, setCalendarData] = useState(null);
  const [reminders, setReminders] = useState(null);
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [selectedDay, setSelectedDay] = useState(null);

  useEffect(() => {
    fetchCalendarData();
    fetchReminders();
  }, []);

  const fetchCalendarData = async () => {
    try {
      const response = await api.get('/impact-reports/calendar');
      setCalendarData(response.data);
    } catch (error) {
      console.error('Failed to fetch calendar data:', error);
      toast.error(t('toast.failed_to_load_calendar'));
    } finally {
      setLoading(false);
    }
  };

  const fetchReminders = async () => {
    try {
      const response = await api.get('/impact-reports/reminders');
      setReminders(response.data);
    } catch (error) {
      console.error('Failed to fetch reminders:', error);
    }
  };

  // Get days in current month
  const getDaysInMonth = (date) => {
    const year = date.getFullYear();
    const month = date.getMonth();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const firstDayOfMonth = new Date(year, month, 1).getDay();
    
    return { daysInMonth, firstDayOfMonth, year, month };
  };

  const { daysInMonth, firstDayOfMonth, year, month } = getDaysInMonth(currentMonth);

  // Get rooms scheduled for a specific day
  const getRoomsForDay = (day) => {
    if (!calendarData?.rooms) return [];
    return calendarData.rooms.filter(room => 
      room.auto_enabled && room.send_day === day
    );
  };

  // Get rooms with reminders for a specific day (3 days before their send_day)
  const getReminderRoomsForDay = (day) => {
    if (!calendarData?.rooms) return [];
    return calendarData.rooms.filter(room => {
      if (!room.auto_enabled) return false;
      const reminderDay = room.send_day - 3;
      // Handle month wrap (simplified - assumes same month for now)
      return reminderDay === day && reminderDay > 0;
    });
  };

  // Navigate months
  const prevMonth = () => {
    setCurrentMonth(new Date(currentMonth.getFullYear(), currentMonth.getMonth() - 1));
    setSelectedDay(null);
  };

  const nextMonth = () => {
    setCurrentMonth(new Date(currentMonth.getFullYear(), currentMonth.getMonth() + 1));
    setSelectedDay(null);
  };

  const monthNames = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ];

  const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  // Generate calendar grid
  const generateCalendarDays = () => {
    const days = [];
    
    // Empty cells for days before the 1st
    for (let i = 0; i < firstDayOfMonth; i++) {
      days.push(null);
    }
    
    // Days of the month
    for (let day = 1; day <= daysInMonth; day++) {
      days.push(day);
    }
    
    return days;
  };

  const calendarDays = generateCalendarDays();
  const today = new Date();
  const isCurrentMonth = today.getMonth() === month && today.getFullYear() === year;

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Navigation />
        <main className="max-w-7xl mx-auto px-4 py-8">
          <div className="animate-pulse space-y-6">
            <div className="h-8 bg-slate-200 rounded w-1/3"></div>
            <div className="h-96 bg-slate-100 rounded-xl"></div>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
              <CalendarCheck size={24} className="text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-800">Impact Report Calendar</h1>
              <p className="text-slate-500">View scheduled monthly impact reports across all your Council Rooms</p>
            </div>
          </div>
        </div>

        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
                <Users size={20} className="text-blue-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-slate-800">{calendarData?.summary?.total_rooms || 0}</p>
                <p className="text-sm text-slate-500">Total Rooms</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-green-100 flex items-center justify-center">
                <Lightning size={20} className="text-green-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-slate-800">{calendarData?.summary?.auto_enabled_count || 0}</p>
                <p className="text-sm text-slate-500">Auto-Send Enabled</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-amber-100 flex items-center justify-center">
                <Crown size={20} className="text-amber-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-slate-800">{calendarData?.summary?.leader_rooms_count || 0}</p>
                <p className="text-sm text-slate-500">Leader Roles</p>
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Calendar */}
          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-hidden">
            {/* Month Navigation */}
            <div className="flex items-center justify-between p-4 border-b border-slate-100">
              <button 
                onClick={prevMonth}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <CaretLeft size={20} className="text-slate-600" />
              </button>
              <h2 className="text-lg font-semibold text-slate-800">
                {monthNames[month]} {year}
              </h2>
              <button 
                onClick={nextMonth}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <CaretRight size={20} className="text-slate-600" />
              </button>
            </div>

            {/* Day Headers */}
            <div className="grid grid-cols-7 border-b border-slate-100">
              {dayNames.map(day => (
                <div key={day} className="p-3 text-center text-sm font-medium text-slate-500">
                  {day}
                </div>
              ))}
            </div>

            {/* Calendar Grid */}
            <div className="grid grid-cols-7">
              {calendarDays.map((day, index) => {
                const roomsForDay = day ? getRoomsForDay(day) : [];
                const reminderRooms = day ? getReminderRoomsForDay(day) : [];
                const hasReports = roomsForDay.length > 0;
                const hasReminders = reminderRooms.length > 0;
                const isToday = isCurrentMonth && day === today.getDate();
                const isSelected = selectedDay === day;

                return (
                  <div
                    key={day ? `day-${day}` : `empty-${index}`}
                    onClick={() => day && setSelectedDay(day === selectedDay ? null : day)}
                    className={`
                      min-h-[80px] p-2 border-b border-r border-slate-100 cursor-pointer transition-colors
                      ${!day ? 'bg-slate-50' : 'hover:bg-slate-50'}
                      ${isSelected ? 'bg-amber-50 ring-2 ring-amber-400 ring-inset' : ''}
                    `}
                  >
                    {day && (
                      <>
                        <div className="flex items-center gap-1 mb-1">
                          <span className={`
                            text-sm font-medium
                            ${isToday ? 'w-7 h-7 rounded-full bg-blue-600 text-white flex items-center justify-center' : 'text-slate-700'}
                          `}>
                            {day}
                          </span>
                          {hasReminders && (
                            <Bell size={12} className="text-purple-500" weight="fill" title={t('impact.reminderDay')} />
                          )}
                        </div>
                        {hasReminders && !hasReports && (
                          <div className="space-y-1">
                            {reminderRooms.slice(0, 2).map((room) => (
                              <div 
                                key={room.room_id}
                                className="text-xs bg-gradient-to-r from-purple-100 to-violet-100 text-purple-700 px-1.5 py-0.5 rounded truncate flex items-center gap-1"
                                title={`Reminder: ${room.room_title}`}
                              >
                                <Bell size={10} />
                                {room.room_title}
                              </div>
                            ))}
                          </div>
                        )}
                        {hasReports && (
                          <div className="space-y-1">
                            {roomsForDay.slice(0, 2).map((room) => (
                              <div 
                                key={room.room_id}
                                className="text-xs bg-gradient-to-r from-amber-100 to-orange-100 text-amber-800 px-1.5 py-0.5 rounded truncate"
                                title={room.room_title}
                              >
                                {room.room_title}
                              </div>
                            ))}
                            {roomsForDay.length > 2 && (
                              <div className="text-xs text-slate-500">
                                +{roomsForDay.length - 2} more
                              </div>
                            )}
                          </div>
                        )}
                      </>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Selected Day Details */}
            {selectedDay && (
              <div className="bg-white rounded-xl border border-slate-200 p-5">
                <h3 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
                  <CalendarBlank size={18} className="text-amber-600" />
                  {monthNames[month]} {selectedDay}
                </h3>
                <div className="space-y-3">
                  {getRoomsForDay(selectedDay).length > 0 ? (
                    getRoomsForDay(selectedDay).map((room, i) => (
                      <div 
                        key={i}
                        className="p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors cursor-pointer"
                        onClick={() => navigate(`/council-rooms/${room.room_id}`)}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-slate-700">{room.room_title}</span>
                          <ArrowRight size={16} className="text-slate-400" />
                        </div>
                        <div className="flex items-center gap-2 mt-1">
                          {room.is_leader ? (
                            <Badge className="bg-amber-100 text-amber-700 text-xs">Leader</Badge>
                          ) : (
                            <Badge className="bg-slate-100 text-slate-600 text-xs">{room.user_role}</Badge>
                          )}
                          <span className="text-xs text-green-600 flex items-center gap-1">
                            <CheckCircle size={12} />
                            Auto-send enabled
                          </span>
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500 py-4 text-center">
                      No impact reports scheduled for this day
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Upcoming Reminders */}
            {reminders?.reminders?.length > 0 && (
              <div className="bg-gradient-to-br from-purple-50 to-violet-50 rounded-xl border border-purple-200 p-5">
                <h3 className="font-semibold text-purple-800 mb-4 flex items-center gap-2">
                  <Bell size={18} className="text-purple-600" weight="fill" />
                  Upcoming Reminders
                </h3>
                <div className="space-y-3">
                  {reminders.reminders.slice(0, 4).map((reminder) => {
                    const reminderDate = new Date(reminder.reminder_date);
                    const sendDate = new Date(reminder.send_date);
                    return (
                      <div 
                        key={`${reminder.room_id}-${reminder.reminder_date}`}
                        className="flex items-center justify-between p-3 bg-white/70 rounded-lg hover:bg-white transition-colors cursor-pointer"
                        onClick={() => navigate(`/council-rooms/${reminder.room_id}`)}
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-purple-100 to-violet-200 flex flex-col items-center justify-center">
                            <span className="text-xs text-purple-600">{monthNames[reminderDate.getMonth()].slice(0, 3)}</span>
                            <span className="text-sm font-bold text-purple-700">{reminderDate.getDate()}</span>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-slate-700 truncate max-w-[120px]">
                              {reminder.room_title}
                            </p>
                            <p className="text-xs text-purple-600">
                              Report on {sendDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                            </p>
                          </div>
                        </div>
                        {reminder.days_until_reminder <= 1 ? (
                          <Badge className="bg-purple-200 text-purple-700 text-xs">Tomorrow</Badge>
                        ) : (
                          <span className="text-xs text-purple-600">{reminder.days_until_reminder} days</span>
                        )}
                      </div>
                    );
                  })}
                </div>
                <p className="text-xs text-purple-600 mt-3 text-center">
                  You'll receive email reminders 3 days before each report
                </p>
              </div>
            )}

            {/* Upcoming Reports */}
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h3 className="font-semibold text-slate-800 mb-4 flex items-center gap-2">
                <ChartPieSlice size={18} className="text-blue-600" />
                Upcoming Reports
              </h3>
              <div className="space-y-3 max-h-[300px] overflow-y-auto">
                {calendarData?.upcoming?.length > 0 ? (
                  calendarData.upcoming.slice(0, 8).map((report) => {
                    const date = new Date(report.date);
                    return (
                      <div 
                        key={`${report.room_id}-${report.date}`}
                        className="flex items-center justify-between p-2 hover:bg-slate-50 rounded-lg transition-colors cursor-pointer"
                        onClick={() => navigate(`/council-rooms/${report.room_id}`)}
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-slate-100 to-slate-200 flex flex-col items-center justify-center">
                            <span className="text-xs text-slate-500">{monthNames[date.getMonth()].slice(0, 3)}</span>
                            <span className="text-sm font-bold text-slate-700">{date.getDate()}</span>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-slate-700 truncate max-w-[150px]">
                              {report.room_title}
                            </p>
                            <p className="text-xs text-slate-500">
                              {date.toLocaleDateString('en-US', { weekday: 'long' })}
                            </p>
                          </div>
                        </div>
                        <ArrowRight size={14} className="text-slate-400" />
                      </div>
                    );
                  })
                ) : (
                  <p className="text-sm text-slate-500 py-4 text-center">
                    No upcoming reports scheduled
                  </p>
                )}
              </div>
            </div>

            {/* Room List */}
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h3 className="font-semibold text-slate-800 mb-4 flex items-center gap-2">
                <Users size={18} className="text-purple-600" />
                All Rooms
              </h3>
              <div className="space-y-2 max-h-[250px] overflow-y-auto">
                {calendarData?.rooms?.map((room) => (
                  <div 
                    key={room.room_id}
                    className="flex items-center justify-between p-2 hover:bg-slate-50 rounded-lg transition-colors cursor-pointer"
                    onClick={() => navigate(`/council-rooms/${room.room_id}`)}
                  >
                    <div className="flex items-center gap-2">
                      {room.auto_enabled ? (
                        <CheckCircle size={16} className="text-green-500" />
                      ) : (
                        <Circle size={16} className="text-slate-300" />
                      )}
                      <span className="text-sm text-slate-700 truncate max-w-[140px]">
                        {room.room_title}
                      </span>
                    </div>
                    {room.auto_enabled && (
                      <span className="text-xs text-slate-500">
                        Day {room.send_day}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Info */}
            <div className="bg-blue-50 rounded-xl p-4 border border-blue-100">
              <div className="flex items-start gap-3">
                <Info size={18} className="text-blue-600 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-blue-800">
                  <p className="font-medium mb-1">How it works</p>
                  <p className="text-blue-700">
                    Impact reports are automatically sent to all room members on the scheduled day each month. 
                    Leaders can configure auto-send in each room's Impact tab.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default ImpactCalendarPage;
