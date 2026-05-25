import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { eventsAPI } from '../../lib/api';
import {
  Calendar,
  MapPin,
  Video,
  Clock,
  ArrowRight,
  Ticket
} from '@phosphor-icons/react';

const EventsSidebarWidget = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [registeredEvents, setRegisteredEvents] = useState([]);
  const [upcomingEvents, setUpcomingEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('registered'); // 'registered' or 'upcoming'

  useEffect(() => {
    fetchEvents();
  }, []);

  const fetchEvents = async () => {
    setLoading(true);
    try {
      // Fetch both in parallel
      const [registeredRes, upcomingRes] = await Promise.all([
        eventsAPI.getUserRegisteredEvents(),
        eventsAPI.getUpcomingEvents(5)
      ]);
      
      // Filter registered events
      const registered = (registeredRes.data.events || []).filter(e => !e.is_past);
      setRegisteredEvents(registered);
      
      // Set upcoming
      setUpcomingEvents(upcomingRes.data.events || []);
    } catch (error) {
      console.error('Failed to fetch events:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatEventDate = (dateStr) => {
    if (!dateStr) return '';
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit'
      });
    } catch {
      return dateStr;
    }
  };

  const displayEvents = activeTab === 'registered' ? registeredEvents : upcomingEvents;

  if (loading) {
    return (
      <div className="gcn-card p-4 animate-pulse">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-4 h-4 bg-slate-200 rounded" />
          <div className="h-4 bg-slate-200 rounded w-24" />
        </div>
        <div className="space-y-3">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-16 bg-slate-100 rounded" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="gcn-card p-4">
      {/* Tab Switcher */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <Calendar size={16} className="text-blue-500" />
          {t('feed.myEvents')}
        </h3>
      </div>
      
      {/* Tabs */}
      <div className="flex bg-slate-100 rounded-lg p-1 mb-3">
        <button
          onClick={() => setActiveTab('registered')}
          className={`flex-1 py-1.5 px-3 rounded-md text-sm font-medium transition-colors ${
            activeTab === 'registered'
              ? 'bg-white text-slate-900 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Ticket size={14} className="inline mr-1" />
          {t('feed.registered')}
        </button>
        <button
          onClick={() => setActiveTab('upcoming')}
          className={`flex-1 py-1.5 px-3 rounded-md text-sm font-medium transition-colors ${
            activeTab === 'upcoming'
              ? 'bg-white text-slate-900 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Clock size={14} className="inline mr-1" />
          {t('feed.upcoming')}
        </button>
      </div>

      {/* Events List */}
      <div className="space-y-2">
        {displayEvents.length === 0 ? (
          <div className="text-center py-4 text-slate-500">
            <Calendar size={24} className="mx-auto text-slate-300 mb-2" />
            <p className="text-sm">
              {activeTab === 'registered' 
                ? t('feed.noRegisteredEvents')
                : t('feed.noUpcomingEvents')}
            </p>
          </div>
        ) : (
          displayEvents.slice(0, 4).map((event) => (
            <div
              key={event.id}
              className="p-2 rounded-lg hover:bg-slate-50 cursor-pointer transition-colors"
              onClick={() => navigate(`/events/${event.id}`)}
            >
              <div className="flex items-start gap-2">
                {/* Event Type Indicator */}
                <div className={`w-1 h-full min-h-[40px] rounded-full mt-0.5 ${
                  event.event_type === 'flash_strategy' ? 'bg-red-500' :
                  event.event_type === 'grand_council' ? 'bg-amber-500' :
                  'bg-purple-500'
                }`} />
                
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-900 truncate">
                    {event.title}
                  </p>
                  
                  <div className="flex items-center gap-2 mt-1 text-xs text-slate-500">
                    <Clock size={12} />
                    <span>{formatEventDate(event.starts_at)}</span>
                  </div>
                  
                  {event.location_name && (
                    <div className="flex items-center gap-1 mt-1 text-xs text-slate-500">
                      {event.format === 'virtual' ? (
                        <Video size={12} />
                      ) : (
                        <MapPin size={12} />
                      )}
                      <span className="truncate">{event.location_name}</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* View All Link */}
      {displayEvents.length > 0 && (
        <Button
          variant="link"
          className="w-full mt-3 text-[var(--gcn-brand-primary)] text-sm"
          onClick={() => navigate('/events')}
        >
          {t('feed.viewAllEvents')}
          <ArrowRight size={14} className="ml-1" />
        </Button>
      )}
    </div>
  );
};

export default EventsSidebarWidget;