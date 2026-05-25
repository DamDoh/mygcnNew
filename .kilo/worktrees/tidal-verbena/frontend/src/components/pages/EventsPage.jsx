import React, { useState, useEffect, lazy, Suspense, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { eventsAPI } from '../../lib/api';
import { formatDate, formatCurrency, EVENT_TYPES, SECTORS } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Input } from '../ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import {
  Calendar,
  MapPin,
  Users,
  Video,
  Lightning,
  Ticket,
  ArrowRight,
  Globe,
  List,
  MapTrifold,
  MagnifyingGlass,
  UserCircle,
  Funnel,
  Clock,
  Plus
} from '@phosphor-icons/react';

// Lazy load map component to avoid SSR issues with Leaflet
const EventsMapView = lazy(() => import('../common/EventsMapView'));

const EventsPage = () => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ type: '', format: '', search: '' });
  const [viewMode, setViewMode] = useState('list'); // 'list' or 'map'
  const [quickFilter, setQuickFilter] = useState('upcoming'); // 'upcoming', 'past', 'all'
  const [sortBy, setSortBy] = useState('date'); // 'date', 'attendees'
  const [myEventsOnly, setMyEventsOnly] = useState(false);
  const [searchInput, setSearchInput] = useState('');

  useEffect(() => {
    fetchEvents();
  }, [filter, myEventsOnly, quickFilter, sortBy]);

  const fetchEvents = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.type) params.event_type = filter.type;
      if (filter.format) params.format = filter.format;
      if (filter.search) params.q = filter.search;
      
      let response;
      if (myEventsOnly) {
        response = await eventsAPI.getUserRegisteredEvents();
        setEvents(response.data.events || []);
      } else {
        // Use search API if there's a search query
        if (filter.search) {
          response = await eventsAPI.search(params);
          setEvents(response.data.events || []);
        } else {
          response = await eventsAPI.list(params);
          setEvents(response.data.events || []);
        }
      }
      
      // Apply client-side filtering for quick filters
      let filteredEvents = response.data.events || [];
      const now = new Date();
      
      if (quickFilter === 'upcoming') {
        filteredEvents = filteredEvents.filter(e => new Date(e.starts_at) > now);
      } else if (quickFilter === 'past') {
        filteredEvents = filteredEvents.filter(e => new Date(e.starts_at) <= now);
      }
      
      // Apply sorting
      if (sortBy === 'date') {
        filteredEvents.sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at));
      } else if (sortBy === 'attendees') {
        filteredEvents.sort((a, b) => (b.attendees_count || 0) - (a.attendees_count || 0));
      } else if (sortBy === 'name') {
        filteredEvents.sort((a, b) => a.title.localeCompare(b.title));
      }
      
      setEvents(filteredEvents);
    } catch (error) {
      console.error('Failed to fetch events:', error);
      setEvents([]);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    setFilter(prev => ({ ...prev, search: searchInput }));
    fetchEvents();
  };

  const clearSearch = () => {
    setSearchInput('');
    setFilter(prev => ({ ...prev, search: '' }));
  };

  const getEventTypeColor = (type) => {
    switch (type) {
      case 'flash_strategy': return 'bg-red-100 text-red-700 border-red-200';
      case 'sector_collision': return 'bg-purple-100 text-purple-700 border-purple-200';
      case 'grand_council': return 'bg-amber-100 text-amber-700 border-amber-200';
      default: return 'bg-slate-100 text-slate-700';
    }
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="events-page">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-2 sm:px-4 py-6 md:py-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-serif font-bold text-slate-900 tracking-tight">{t('events.assemblyGrounds')}</h1>
            <p className="text-slate-600 mt-1">{t('events.subtitle')}</p>
          </div>
          
          <Button className="btn-gold" onClick={() => navigate('/events/create')} data-testid="create-event-btn">
            <Calendar size={20} className="mr-1.5" />
            {t('events.organizeEvent')}
          </Button>
        </div>

        {/* Search Bar */}
        <div className="gcn-card p-4 mb-6">
          <form onSubmit={handleSearch} className="flex gap-3">
            <div className="flex-1 relative">
              <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                placeholder={t('events.searchEvents')}
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                className="pl-10"
                data-testid="search-events-input"
              />
              {searchInput && (
                <button
                  type="button"
                  onClick={clearSearch}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  ×
                </button>
              )}
            </div>
            <Button type="submit" className="btn-primary">
              <MagnifyingGlass size={18} className="mr-2" />
              {t('events.search')}
            </Button>
          </form>
        </div>

        {/* Quick Filters Tabs */}
        <div className="gcn-card p-1 mb-6 flex">
          <button
            onClick={() => setQuickFilter('upcoming')}
            className={`flex-1 py-2 px-4 rounded-md font-medium transition-colors ${
              quickFilter === 'upcoming'
                ? 'bg-[var(--gcn-brand-primary)] text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
            data-testid="filter-upcoming"
          >
            <Clock size={16} className="inline mr-2" />
            {t('events.upcoming')}
          </button>
          <button
            onClick={() => setQuickFilter('past')}
            className={`flex-1 py-2 px-4 rounded-md font-medium transition-colors ${
              quickFilter === 'past'
                ? 'bg-[var(--gcn-brand-primary)] text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
            data-testid="filter-past"
          >
            {t('events.past')}
          </button>
          <button
            onClick={() => setQuickFilter('all')}
            className={`flex-1 py-2 px-4 rounded-md font-medium transition-colors ${
              quickFilter === 'all'
                ? 'bg-[var(--gcn-brand-primary)] text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
            data-testid="filter-all"
          >
            {t('events.allEvents')}
          </button>
        </div>

        {/* Filters */}
        <div className="gcn-card p-4 mb-6">
          <div className="flex flex-wrap items-center gap-4">
            <Select value={filter.type || "all"} onValueChange={(v) => setFilter({ ...filter, type: v === "all" ? "" : v })}>
              <SelectTrigger className="w-48" data-testid="filter-event-type">
                <SelectValue placeholder={t('events.allEventTypes')} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">{t('events.allTypes')}</SelectItem>
                <SelectItem value="flash_strategy">{t('events.flashStrategy')}</SelectItem>
                <SelectItem value="sector_collision">{t('events.sectorCollision')}</SelectItem>
                <SelectItem value="grand_council">{t('events.grandCouncil')}</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={filter.format || "all"} onValueChange={(v) => setFilter({ ...filter, format: v === "all" ? "" : v })}>
              <SelectTrigger className="w-40" data-testid="filter-format">
                <SelectValue placeholder={t('events.allFormats')} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">{t('events.allFormats')}</SelectItem>
                <SelectItem value="physical">{t('events.physical')}</SelectItem>
                <SelectItem value="virtual">{t('events.virtual')}</SelectItem>
                <SelectItem value="hybrid">{t('events.hybrid')}</SelectItem>
              </SelectContent>
            </Select>

            {/* My Events Toggle */}
            <button
              onClick={() => setMyEventsOnly(!myEventsOnly)}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg border-2 transition-colors ${
                myEventsOnly 
                  ? 'border-[var(--gcn-brand-primary)] bg-blue-50 text-[var(--gcn-brand-primary)]' 
                  : 'border-slate-200 text-slate-600 hover:border-slate-300'
              }`}
              data-testid="my-events-toggle"
            >
              <UserCircle size={18} />
              {t('events.myEvents')}
            </button>

            {/* Sort Dropdown */}
            <Select value={sortBy} onValueChange={setSortBy}>
              <SelectTrigger className="w-36" data-testid="sort-by">
                <Funnel size={16} className="mr-2" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="date">{t('events.startTime')}</SelectItem>
                <SelectItem value="attendees">{t('events.attendees')}</SelectItem>
                <SelectItem value="name">{t('events.name')}</SelectItem>
              </SelectContent>
            </Select>

            {/* View Toggle */}
            <div className="flex-1" />
            <div className="flex items-center bg-slate-100 rounded-lg p-1">
              <button
                onClick={() => setViewMode('list')}
                className={`px-3 py-1.5 rounded-md flex items-center gap-1.5 text-sm font-medium transition-colors ${
                  viewMode === 'list' 
                    ? 'bg-white shadow text-slate-900' 
                    : 'text-slate-600 hover:text-slate-900'
                }`}
                data-testid="view-list"
              >
                <List size={16} />
                {t('events.listView')}
              </button>
              <button
                onClick={() => setViewMode('map')}
                className={`px-3 py-1.5 rounded-md flex items-center gap-1.5 text-sm font-medium transition-colors ${
                  viewMode === 'map' 
                    ? 'bg-white shadow text-slate-900' 
                    : 'text-slate-600 hover:text-slate-900'
                }`}
                data-testid="view-map"
              >
                <MapTrifold size={16} />
                {t('events.mapView')}
              </button>
            </div>
          </div>
        </div>

        {/* Map View */}
        {viewMode === 'map' && !loading && (
          <Suspense fallback={
            <div className="gcn-card p-12 text-center">
              <div className="animate-spin w-8 h-8 border-2 border-slate-300 border-t-[var(--gcn-brand-primary)] rounded-full mx-auto" />
              <p className="mt-4 text-slate-500">Loading map...</p>
            </div>
          }>
            <div className="mb-6">
              <EventsMapView events={events} />
            </div>
          </Suspense>
        )}

        {/* Events Grid */}
        {viewMode === 'list' && loading ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3, 4, 5, 6].map(i => (
              <div key={i} className="gcn-card animate-pulse">
                <div className="h-32 bg-slate-200" />
                <div className="p-5 space-y-3">
                  <div className="h-5 bg-slate-200 rounded w-3/4" />
                  <div className="h-4 bg-slate-100 rounded w-full" />
                </div>
              </div>
            ))}
          </div>
        ) : viewMode === 'list' && events.length === 0 ? (
          <div className="gcn-card p-12 text-center">
            <Calendar size={48} className="mx-auto text-slate-300" />
            <h3 className="mt-4 font-semibold text-slate-700">
              {myEventsOnly ? t('events.noMyEvents') : t('events.noEvents')}
            </h3>
            <p className="text-sm text-slate-500 mt-1">
              {myEventsOnly 
                ? 'Register for events to see them here'
                : filter.search 
                  ? 'Try adjusting your search or filters'
                  : 'Be the first to organize a gathering'
              }
            </p>
            {!myEventsOnly && (
              <Button 
                className="mt-4 btn-primary"
                onClick={() => navigate('/events/create')}
              >
                <Plus size={18} className="mr-2" />
                Create Event
              </Button>
            )}
          </div>
        ) : viewMode === 'list' ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {events.map((event) => (
              <EventCard 
                key={event.id}
                event={event}
                typeColor={getEventTypeColor(event.event_type)}
                onClick={() => navigate(`/events/${event.id}`)}
              />
            ))}
          </div>
        ) : null}
      </main>
    </div>
  );
};

const EventCard = ({ event, typeColor, onClick }) => {
  const { t } = useTranslation();
  const eventTypeInfo = EVENT_TYPES[event.event_type] || { name: event.event_type };
  const isUpcoming = new Date(event.starts_at) > new Date();
  const isFull = event.attendees_count >= event.max_attendees;
  const hasImage = event.cover_image || (event.gallery_images && event.gallery_images.length > 0);
  const displayImage = event.cover_image || (event.gallery_images && event.gallery_images[0]);

  return (
    <div 
      className="gcn-card event-card overflow-hidden cursor-pointer"
      onClick={onClick}
      data-testid={`event-card-${event.id}`}
    >
      {/* Header with type color or cover image */}
      <div 
        className={`relative flex items-end p-4 ${hasImage ? 'h-40' : 'h-24'}`}
        style={{ 
          background: hasImage 
            ? `url(${displayImage}) center/cover no-repeat, linear-gradient(to bottom, rgba(0,0,0,0.3), rgba(0,0,0,0.7))`
            : event.event_type === 'flash_strategy' 
            ? 'linear-gradient(135deg, #991b1b 0%, #dc2626 100%)'
            : event.event_type === 'grand_council'
            ? 'linear-gradient(135deg, #92400e 0%, #d97706 100%)'
            : 'linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%)'
        }}
      >
        <Badge className={`event-card-badge ${typeColor}`}>
          {event.event_type === 'flash_strategy' && <Lightning size={12} className="mr-1" />}
          {eventTypeInfo.name}
        </Badge>
        
        <div className={hasImage ? "text-white mt-auto pt-4" : "text-white"}>
          <div className="flex items-center gap-1 text-xs text-white/70">
            {event.format === 'virtual' ? <Video size={14} /> : <MapPin size={14} />}
            <span className="capitalize">{event.format}</span>
          </div>
        </div>
      </div>
      
      <div className="p-5">
        <h3 className="font-serif font-bold text-lg text-slate-900 dark:text-slate-100 leading-tight line-clamp-2">
          {event.title}
        </h3>
        
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 line-clamp-2">
          {event.description}
        </p>
        
        {/* Sector requirements */}
        {event.sector_requirements?.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-3">
            {event.sector_requirements.slice(0, 4).map(sector => (
              <SectorBadge key={sector} sector={sector} size="small" />
            ))}
            {event.sector_requirements.length > 4 && (
              <span className="text-xs text-slate-400 dark:text-slate-500">+{event.sector_requirements.length - 4}</span>
            )}
          </div>
        )}
        
        {/* Event Info */}
        <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-700 space-y-2 text-sm">
          <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
            <Calendar size={16} className="text-slate-400 dark:text-slate-500" />
            <span>{formatDate(event.starts_at)}</span>
            {isUpcoming && !isFull && <Badge variant="outline" className="ml-auto text-green-600 border-green-200">{t('events.upcoming')}</Badge>}
            {isFull && <Badge variant="outline" className="ml-auto text-red-600 border-red-200">{t('events.full')}</Badge>}
          </div>
          
          {event.location_name && (
            <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
              <MapPin size={16} className="text-slate-400 dark:text-slate-500" />
              <span className="truncate">{event.location_name}</span>
            </div>
          )}
          
          <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
            <Users size={16} className="text-slate-400 dark:text-slate-500" />
            <span>{event.attendees_count || 0} / {event.max_attendees} attendees</span>
          </div>
        </div>
        
        {/* CTA */}
        <Button className="w-full mt-4 btn-primary" data-testid={`view-event-${event.id}`}>
          {t('events.viewDetails')}
          <ArrowRight size={18} className="ml-1" />
        </Button>
      </div>
    </div>
  );
};

export default EventsPage;
