import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { eventsAPI } from '../../../lib/api';
import { SectorBadge } from '../../common/SectorBadge';
import { Button } from '../../ui/button';
import { toast } from 'sonner';
import {
  Calendar,
  UsersThree,
  Users,
  Clock,
  MapPin,
  Video,
  CheckCircle,
  Ticket,
  X
} from '@phosphor-icons/react';

export const SharedEventCard = ({ post, onNavigate, currentUserId }) => {
  const { t } = useTranslation();
  const [rsvpStatus, setRsvpStatus] = useState(null);
  const [attendeesCount, setAttendeesCount] = useState(post.shared_event.attendees_count || 0);
  const [loading, setLoading] = useState(false);
  const [checkingStatus, setCheckingStatus] = useState(true);

  useEffect(() => {
    const checkRSVPStatus = async () => {
      try {
        const response = await eventsAPI.getRSVPStatus(post.shared_event.id);
        setRsvpStatus(response.data.is_registered ? 'registered' : null);
        setAttendeesCount(response.data.attendees_count || attendeesCount);
      } catch (error) {
        // Silently handle
      } finally {
        setCheckingStatus(false);
      }
    };
    checkRSVPStatus();
  }, [post.shared_event.id]);

  const handleRSVP = async (e) => {
    e.stopPropagation();
    setLoading(true);
    try {
      if (rsvpStatus === 'registered') {
        const response = await eventsAPI.quickRSVP(post.shared_event.id, { cancel: true });
        setRsvpStatus(null);
        setAttendeesCount(response.data.attendees_count);
        toast.success(t('feed.rsvpCancelled'));
      } else {
        const response = await eventsAPI.quickRSVP(post.shared_event.id, {});
        if (response.data.status === 'requires_payment') {
          toast.info(t('feed.ticketRequired'));
          onNavigate(`/events/${post.shared_event.id}`);
          return;
        }
        setRsvpStatus('registered');
        setAttendeesCount(response.data.attendees_count);
        toast.success(t('feed.youreGoing'));
      }
    } catch (error) {
      const message = error.response?.data?.detail || t('feed.rsvpFailed');
      toast.error(message);
      if (message.includes('capacity')) {
        onNavigate(`/events/${post.shared_event.id}`);
      }
    } finally {
      setLoading(false);
    }
  };

  const eventDate = new Date(post.shared_event.starts_at);
  const isPastEvent = eventDate < new Date();

  return (
    <div className="mt-3 p-4 bg-gradient-to-r from-slate-50 to-blue-50/30 dark:from-slate-800/50 dark:to-blue-900/20 border border-slate-200 dark:border-slate-700 rounded-lg">
      <div className="cursor-pointer hover:opacity-80 transition-opacity" onClick={() => onNavigate(`/events/${post.shared_event.id}`)}>
        <div className="flex items-center gap-2 mb-2">
          <Calendar size={16} className="text-blue-600" />
          <span className="text-xs font-medium text-blue-700 uppercase tracking-wide">{t('feed.sharedEvent')}</span>
          {post.visibility === 'connections' && (
            <span className="text-xs text-slate-400 flex items-center gap-1">
              <UsersThree size={12} />
              {t('feed.connectionsOnly')}
            </span>
          )}
        </div>
        <h4 className="font-semibold text-slate-900 dark:text-slate-100 line-clamp-2">{post.shared_event.title}</h4>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{post.shared_event.description_preview}</p>
      </div>

      <div className="flex flex-wrap gap-3 mt-3 text-sm text-slate-500 dark:text-slate-400">
        <span className="flex items-center gap-1">
          <Clock size={14} />
          {eventDate.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
        </span>
        <span className="flex items-center gap-1">
          {post.shared_event.format === 'virtual' ? <Video size={14} /> : <MapPin size={14} />}
          {post.shared_event.location_name || t('events.virtual')}
        </span>
        <span className="flex items-center gap-1">
          <Users size={14} />
          {attendeesCount} {t('feed.attending')}
        </span>
      </div>

      {post.shared_event.sector_requirements?.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mt-2">
          {post.shared_event.sector_requirements.slice(0, 3).map(sector => (
            <SectorBadge key={sector} sector={sector} size="small" />
          ))}
        </div>
      )}

      {!isPastEvent && (
        <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-700 flex items-center justify-between">
          <div className="flex items-center gap-2">
            {rsvpStatus === 'registered' ? (
              <span className="flex items-center gap-1.5 text-sm text-green-600 font-medium">
                <CheckCircle size={18} weight="fill" />
                {t('feed.youreGoing')}
              </span>
            ) : (
              <span className="text-sm text-slate-500 dark:text-slate-400">{t('feed.interestedInEvent')}</span>
            )}
          </div>
          <div className="flex items-center gap-2">
            {rsvpStatus === 'registered' ? (
              <>
                <Button variant="outline" size="sm" onClick={handleRSVP} disabled={loading || checkingStatus} className="text-red-600 hover:bg-red-50" data-testid="cancel-rsvp-btn">
                  {loading ? <div className="w-4 h-4 border-2 border-red-300 border-t-red-600 rounded-full animate-spin" /> : <><X size={16} className="mr-1" />{t('common.cancel')}</>}
                </Button>
                <Button variant="outline" size="sm" onClick={(e) => { e.stopPropagation(); onNavigate(`/events/${post.shared_event.id}`); }} data-testid="view-ticket-btn">
                  <Ticket size={16} className="mr-1" />{t('feed.viewTicket')}
                </Button>
              </>
            ) : (
              <Button size="sm" className="btn-gold" onClick={handleRSVP} disabled={loading || checkingStatus} data-testid="rsvp-btn">
                {loading || checkingStatus ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <><CheckCircle size={16} className="mr-1" />{t('feed.rsvp')}</>}
              </Button>
            )}
          </div>
        </div>
      )}

      {isPastEvent && (
        <div className="mt-4 pt-3 border-t border-slate-200">
          <span className="text-sm text-slate-400">{t('feed.eventEnded')}</span>
        </div>
      )}
    </div>
  );
};
