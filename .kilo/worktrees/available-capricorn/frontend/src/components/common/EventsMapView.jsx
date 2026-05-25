import React, { useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import { formatDate, EVENT_TYPES, SECTORS } from '../../lib/utils';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { Calendar, Users, MapPin } from '@phosphor-icons/react';

// Fix for default marker icons in React-Leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

// Custom marker icons for different event types
const createCustomIcon = (eventType) => {
  const colors = {
    flash_strategy: '#ef4444', // red
    sector_collision: '#f59e0b', // amber
    grand_council: '#0f2c59', // navy
  };
  
  const color = colors[eventType] || '#6b7280';
  
  return L.divIcon({
    className: 'custom-marker',
    html: `
      <div style="
        background: ${color};
        width: 32px;
        height: 32px;
        border-radius: 50% 50% 50% 0;
        transform: rotate(-45deg);
        border: 3px solid white;
        box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <div style="
          transform: rotate(45deg);
          color: white;
          font-size: 14px;
          font-weight: bold;
        ">
          ${eventType === 'flash_strategy' ? '⚡' : eventType === 'grand_council' ? '🏛' : '🤝'}
        </div>
      </div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
  });
};

// Sample coordinates for common cities (in a real app, you'd geocode addresses)
const CITY_COORDS = {
  'new york': [40.7128, -74.0060],
  'london': [51.5074, -0.1278],
  'paris': [48.8566, 2.3522],
  'tokyo': [35.6762, 139.6503],
  'geneva': [46.2044, 6.1432],
  'davos': [46.8027, 9.8360],
  'berlin': [52.5200, 13.4050],
  'sydney': [-33.8688, 151.2093],
  'singapore': [1.3521, 103.8198],
  'dubai': [25.2048, 55.2708],
  'san francisco': [37.7749, -122.4194],
  'washington': [38.9072, -77.0369],
  'brussels': [50.8503, 4.3517],
  'zurich': [47.3769, 8.5417],
  'default': [20, 0], // Center of world
};

// Helper to get coordinates from location string
const getCoordinates = (location) => {
  if (!location) return null;
  
  const locationLower = location.toLowerCase();
  for (const [city, coords] of Object.entries(CITY_COORDS)) {
    if (locationLower.includes(city)) {
      // Add small random offset to prevent overlapping markers
      return [
        coords[0] + (Math.random() - 0.5) * 0.01,
        coords[1] + (Math.random() - 0.5) * 0.01
      ];
    }
  }
  
  // Return random position if city not found
  return [
    20 + (Math.random() - 0.5) * 60,
    0 + (Math.random() - 0.5) * 100
  ];
};

// Component to fit map bounds to markers
const FitBounds = ({ events }) => {
  const map = useMap();
  
  useEffect(() => {
    if (events.length > 0) {
      const coords = events
        .map(e => getCoordinates(e.location_name))
        .filter(c => c !== null);
      
      if (coords.length > 0) {
        const bounds = L.latLngBounds(coords);
        map.fitBounds(bounds, { padding: [50, 50], maxZoom: 5 });
      }
    }
  }, [events, map]);
  
  return null;
};

const EventsMapView = ({ events }) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  
  // Filter events that have locations
  const eventsWithLocations = useMemo(() => {
    return events
      .filter(e => e.location_name || e.format === 'physical' || e.format === 'hybrid')
      .map(e => ({
        ...e,
        coordinates: getCoordinates(e.location_name)
      }))
      .filter(e => e.coordinates);
  }, [events]);
  
  if (eventsWithLocations.length === 0) {
    return (
      <div className="gcn-card p-12 text-center">
        <MapPin size={48} className="mx-auto text-slate-300" />
        <h3 className="mt-4 font-semibold text-slate-700">No physical events to display</h3>
        <p className="text-sm text-slate-500 mt-1">
          Events with physical locations will appear on the map
        </p>
      </div>
    );
  }

  return (
    <div className="gcn-card overflow-hidden" data-testid="events-map-view">
      <div className="h-[500px] relative">
        <MapContainer
          center={[30, 0]}
          zoom={2}
          style={{ height: '100%', width: '100%' }}
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          
          <FitBounds events={eventsWithLocations} />
          
          {eventsWithLocations.map((event) => (
            <Marker
              key={event.id}
              position={event.coordinates}
              icon={createCustomIcon(event.event_type)}
            >
              <Popup className="event-popup" minWidth={280} maxWidth={320}>
                <div className="p-1">
                  <div className="flex items-start gap-2 mb-2">
                    <span className={`px-2 py-0.5 text-xs rounded font-medium ${
                      event.event_type === 'flash_strategy' ? 'bg-red-100 text-red-700' :
                      event.event_type === 'grand_council' ? 'bg-navy-100 text-navy-700 bg-[#0f2c59]/10 text-[#0f2c59]' :
                      'bg-amber-100 text-amber-700'
                    }`}>
                      {EVENT_TYPES[event.event_type]?.name || event.event_type}
                    </span>
                  </div>
                  
                  <h3 className="font-serif font-bold text-slate-900 text-lg leading-tight mb-2">
                    {event.title}
                  </h3>
                  
                  <div className="space-y-1 text-sm text-slate-600 mb-3">
                    <div className="flex items-center gap-2">
                      <Calendar size={14} />
                      <span>{formatDate(event.starts_at)}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <MapPin size={14} />
                      <span className="truncate">{event.location_name || t('events.tbd')}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Users size={14} />
                      <span>{event.attendees_count || 0} / {event.max_attendees} attending</span>
                    </div>
                  </div>
                  
                  {event.sector_requirements?.length > 0 && (
                    <div className="flex flex-wrap gap-1 mb-3">
                      {event.sector_requirements.map(s => (
                        <SectorBadge key={s} sector={s} size="small" />
                      ))}
                    </div>
                  )}
                  
                  <Button 
                    size="sm" 
                    className="w-full btn-primary"
                    onClick={() => navigate(`/events/${event.id}`)}
                  >
                    {t('events.viewEvent')}
                  </Button>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
        
        {/* Legend */}
        <div className="absolute bottom-4 left-4 bg-white rounded-lg shadow-lg p-3 z-[1000]">
          <p className="text-xs font-semibold text-slate-700 mb-2">Event Types</p>
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 text-xs">
              <div className="w-3 h-3 rounded-full bg-red-500" />
              <span>{t('eventsMap.flashStrategy')}</span>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <div className="w-3 h-3 rounded-full bg-amber-500" />
              <span>{t('eventsMap.sectorCollision')}</span>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <div className="w-3 h-3 rounded-full bg-[#0f2c59]" />
              <span>{t('eventsMap.grandCouncil')}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EventsMapView;
