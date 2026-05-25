import React, { useState, useEffect } from 'react';
import { format, parseISO } from 'date-fns';
import { useTranslation } from 'react-i18next';
import { Clock, MapPin, Video, Users, Pencil, Trash, Download, Bookmark, BookmarkSimple as BookmarkSlash } from '@phosphor-icons/react';
import { Card } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { useAuth } from '../../context/AuthContext';
import { toast } from 'sonner';

export function SessionCard({ session, event, onEdit, onDelete, isOrganizer, onBookmarkChange }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const startTime = format(parseISO(session.starts_at), 'HH:mm');
  const endTime = format(parseISO(session.ends_at), 'HH:mm');
  const isBreak = session.is_break;
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [bookmarkId, setBookmarkId] = useState(null);
  const [bookmarkNotes, setBookmarkNotes] = useState('');

  // Check if already bookmarked on mount
  useEffect(() => {
    if (user && session.id) {
      // This would ideally come from a context or prop
      // For now, we'll rely on parent to pass bookmark state
    }
  }, [user, session.id]);

  const handleBookmarkToggle = async () => {
    if (!user) {
      toast.error(t('auth.loginRequired') || 'Please login to bookmark');
      return;
    }

    try {
      if (isBookmarked) {
        await eventsAPI.removeScheduleBookmark(event.id, bookmarkId);
        setIsBookmarked(false);
        setBookmarkId(null);
        setBookmarkNotes('');
        onBookmarkChange?.(session.id, false);
        toast.success(t('events.schedule.bookmark.removed'));
      } else {
        const result = await eventsAPI.addScheduleBookmark(event.id, {
          session_id: session.id,
          notes: bookmarkNotes || undefined
        });
        setIsBookmarked(true);
        setBookmarkId(result.data.bookmark.id);
        onBookmarkChange?.(session.id, true);
        toast.success(t('events.schedule.bookmark.added'));
      }
    } catch (error) {
      toast.error(t('events.schedule.bookmark.error'));
    }
  };

  return (
    <Card className={`p-4 ${isBreak ? 'bg-slate-50 border-slate-200' : ''}`}>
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
              <h4 className={`font-semibold ${isBreak ? 'text-slate-600 italic' : 'text-slate-900'}`}>
                {session.title}
              </h4>
              {session.description && (
                <p className="text-sm text-slate-600 mt-1">{session.description}</p>
              )}
            </div>
            <div className="flex gap-2">
              {isOrganizer ? (
                <>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onEdit?.(session)}
                    title={t('events.schedule.session.edit')}
                  >
                    <Pencil size={14} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onDelete?.(session.id)}
                    className="text-red-600 hover:text-red-700"
                    title={t('events.schedule.session.delete')}
                  >
                    <Trash size={14} />
                  </Button>
                </>
              ) : (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleBookmarkToggle}
                  title={isBookmarked ? t('events.schedule.bookmark.remove') : t('events.schedule.bookmark.add')}
                  className={isBookmarked ? 'text-blue-600' : ''}
                >
                  {isBookmarked ? <Bookmark size={14} weight="fill" /> : <Bookmark size={14} />}
                </Button>
              )}
            </div>
          </div>
          <div className="flex items-center gap-4 mt-2 text-sm text-slate-500">
            {session.location && (
              <span className="flex items-center gap-1">
                <MapPin size={14} />
                {session.location}
              </span>
            )}
            {event?.format === 'virtual' && !session.location && (
              <span className="flex items-center gap-1">
                <Video size={14} />
                {t('events.schedule.session.virtualRoom')}
              </span>
            )}
            {session.speakers && session.speakers.length > 0 && (
              <span className="flex items-center gap-1">
                <Users size={14} />
                {t('events.schedule.session.speakersCount', { count: session.speakers.length })}
              </span>
            )}
            {session.max_attendees && (
              <span className="flex items-center gap-1">
                <Users size={14} />
                {t('events.schedule.session.maxAttendeesLabel', { count: session.max_attendees })}
              </span>
            )}
          </div>
          {session.prerequisites && session.prerequisites.length > 0 && (
            <div className="mt-2 text-xs text-amber-600">
              {t('events.schedule.session.prerequisites', { items: session.prerequisites.join(', ') })}
            </div>
          )}
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <Badge variant="secondary" className="capitalize">
              {session.session_type?.replace('_', ' ') || t('events.schedule.session.title')}
            </Badge>
            {isBreak && (
              <Badge variant="outline">{t('events.schedule.session.breakBadge')}</Badge>
            )}
            {session.registration_required && (
              <Badge variant="outline" className="bg-blue-50">{t('events.schedule.session.registrationBadge')}</Badge>
            )}
            {session.is_recurring && !session.parent_session_id && (
              <Badge variant="outline" className="bg-purple-50 text-purple-700 border-purple-200">
                🔄 {t('events.schedule.session.recurring')}
              </Badge>
            )}
            {session.is_recurring && session.parent_session_id && (
              <Badge variant="outline" className="bg-slate-50 text-slate-600">
                {t('events.schedule.session.recurring')}
              </Badge>
            )}
          </div>
          
          {/* Actions for attendees */}
          {!isOrganizer && (
            <div className="mt-3 pt-3 border-t border-slate-100 flex gap-2">
              <Button
                variant="ghost"
                size="sm"
                className="text-slate-600 hover:text-slate-800"
                onClick={async (e) => {
                  e.stopPropagation();
                  try {
                    const response = await eventsAPI.exportScheduleICS(event.id);
                    const blob = new Blob([response.data], { type: 'text/calendar' });
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `session-${session.id}.ics`;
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
                {t('events.schedule.export.singleSession')}
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={async (e) => {
                  e.stopPropagation();
                  if (!user) {
                    toast.error(t('auth.loginRequired') || 'Please login');
                    return;
                  }
                  try {
                    if (isBookmarked) {
                      await eventsAPI.removeScheduleBookmark(event.id, bookmarkId);
                      setIsBookmarked(false);
                      setBookmarkId(null);
                      onBookmarkChange?.(session.id, false);
                      toast.success(t('events.schedule.bookmark.removed'));
                    } else {
                      const result = await eventsAPI.addScheduleBookmark(event.id, {
                        session_id: session.id
                      });
                      setIsBookmarked(true);
                      setBookmarkId(result.data.bookmark.id);
                      onBookmarkChange?.(session.id, true);
                      toast.success(t('events.schedule.bookmark.added'));
                    }
                  } catch (error) {
                    toast.error(t('events.schedule.bookmark.error'));
                  }
                }}
                title={isBookmarked ? t('events.schedule.bookmark.remove') : t('events.schedule.bookmark.add')}
                className={isBookmarked ? 'text-blue-600' : 'text-slate-600'}
              >
                {isBookmarked ? <Bookmark size={14} weight="fill" /> : <Bookmark size={14} />}
              </Button>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}
