import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Badge } from '../ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import api from '../../lib/api';
import { formatRelativeTime } from '../../lib/utils';
import {
  Calendar,
  Clock,
  Plus,
  VideoCamera,
  GoogleLogo,
  MicrosoftTeamsLogo,
  Link as LinkIcon,
  MapPin,
  Users,
  Bell,
  EnvelopeSimple,
  Check,
  X,
  Question,
  Copy,
  PaperPlaneTilt,
  Trash,
  Globe,
  CaretDown
} from '@phosphor-icons/react';

const PLATFORM_CONFIG = {
  zoom: { icon: VideoCamera, label: 'Zoom', color: 'bg-blue-100 text-blue-700' },
  google_meet: { icon: GoogleLogo, label: 'Google Meet', color: 'bg-red-100 text-red-700' },
  microsoft_teams: { icon: MicrosoftTeamsLogo, label: 'Microsoft Teams', color: 'bg-purple-100 text-purple-700' },
  webex: { icon: VideoCamera, label: 'Cisco Webex', color: 'bg-green-100 text-green-700' },
  other: { icon: LinkIcon, label: 'Other', color: 'bg-slate-100 text-slate-700' },
  in_person: { icon: MapPin, label: 'In Person', color: 'bg-amber-100 text-amber-700' },
};

const RSVP_CONFIG = {
  pending: { icon: Question, label: 'Pending', color: 'bg-slate-100 text-slate-600' },
  accepted: { icon: Check, label: 'Accepted', color: 'bg-green-100 text-green-700' },
  declined: { icon: X, label: 'Declined', color: 'bg-red-100 text-red-700' },
  tentative: { icon: Question, label: 'Tentative', color: 'bg-amber-100 text-amber-700' },
};

export const MeetingScheduler = ({ roomId, canSchedule, currentUserId }) => {
  const { t } = useTranslation();
  const [meetings, setMeetings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [scheduleDialogOpen, setScheduleDialogOpen] = useState(false);
  const [selectedMeeting, setSelectedMeeting] = useState(null);
  const [detailDialogOpen, setDetailDialogOpen] = useState(false);

  useEffect(() => {
    fetchMeetings();
  }, [roomId]);

  const fetchMeetings = async () => {
    try {
      const response = await api.get(`/council-rooms/${roomId}/meetings/upcoming`);
      setMeetings(response.data.meetings || []);
    } catch (error) {
      console.error('Failed to fetch meetings:', error);
    } finally {
      setLoading(false);
    }
  };

  const openMeetingDetail = (meeting) => {
    setSelectedMeeting(meeting);
    setDetailDialogOpen(true);
  };

  const handleRSVP = async (meetingId, status) => {
    try {
      await api.patch(`/council-rooms/${roomId}/meetings/${meetingId}/rsvp`, { status });
      toast.success(t('toast.rsvpUpdatedToStatus', { status }));
      fetchMeetings();
     } catch (error) {
       toast.error(t('toast.failed_to_update_rsvp'));
     }
  };

  const sendReminder = async (meetingId) => {
    try {
      await api.post(`/council-rooms/${roomId}/meetings/${meetingId}/send-reminder`);
      toast.success(t('toast.reminder_sent_to_all_attendees'));
    } catch (error) {
      toast.error(t('toast.failed_to_send_reminder'));
    }
  };

  const cancelMeeting = async (meetingId) => {
    if (!window.confirm('Cancel this meeting? All attendees will be notified.')) return;
    try {
      await api.delete(`/council-rooms/${roomId}/meetings/${meetingId}`);
      toast.success(t('toast.meeting_cancelled'));
      fetchMeetings();
      setDetailDialogOpen(false);
    } catch (error) {
      toast.error(t('toast.failed_to_cancel_meeting'));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900 flex items-center gap-2">
          <Calendar size={20} className="text-blue-600" />
          Upcoming Meetings
        </h3>
        {canSchedule && (
          <Button size="sm" onClick={() => setScheduleDialogOpen(true)} className="btn-primary">
            <Plus size={16} className="mr-1" /> Schedule Meeting
          </Button>
        )}
      </div>

      {loading ? (
        <div className="text-center py-8">
          <div className="animate-spin w-6 h-6 border-2 border-[var(--gcn-brand-primary)] border-t-transparent rounded-full mx-auto"></div>
        </div>
      ) : meetings.length === 0 ? (
        <div className="text-center py-8 bg-slate-50 rounded-lg">
          <Calendar size={32} className="mx-auto text-slate-300 mb-2" />
          <p className="text-sm text-slate-500">No upcoming meetings</p>
          {canSchedule && (
            <Button variant="ghost" size="sm" onClick={() => setScheduleDialogOpen(true)} className="mt-2">
              Schedule the first meeting
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {meetings.map(meeting => (
            <MeetingCard 
              key={meeting.id}
              meeting={meeting}
              currentUserId={currentUserId}
              onRSVP={handleRSVP}
              onClick={() => openMeetingDetail(meeting)}
            />
          ))}
        </div>
      )}

      <ScheduleMeetingDialog
        open={scheduleDialogOpen}
        onOpenChange={setScheduleDialogOpen}
        roomId={roomId}
        onSuccess={fetchMeetings}
      />

      <MeetingDetailDialog
        open={detailDialogOpen}
        onOpenChange={setDetailDialogOpen}
        meeting={selectedMeeting}
        currentUserId={currentUserId}
        canManage={canSchedule}
        onRSVP={handleRSVP}
        onSendReminder={sendReminder}
        onCancel={cancelMeeting}
      />
    </div>
  );
};

const MeetingCard = ({ meeting, currentUserId, onRSVP, onClick }) => {
  const platformConfig = PLATFORM_CONFIG[meeting.platform] || PLATFORM_CONFIG.other;
  const PlatformIcon = platformConfig.icon;
  
  const myAttendee = meeting.attendees?.find(a => a.user_id === currentUserId);
  const myStatus = myAttendee?.status || 'pending';
  const rsvpConfig = RSVP_CONFIG[myStatus];
  
  const acceptedCount = meeting.attendees?.filter(a => a.status === 'accepted').length || 0;
  const totalCount = meeting.attendees?.length || 0;

  return (
    <div 
      className="bg-white rounded-xl border border-slate-200 hover:border-blue-300 hover:shadow-md transition-all cursor-pointer overflow-hidden"
      onClick={onClick}
    >
      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <div className={`w-8 h-8 rounded-lg ${platformConfig.color} flex items-center justify-center`}>
                <PlatformIcon size={18} />
              </div>
              <div>
                <h4 className="font-semibold text-slate-900">{meeting.title}</h4>
                <Badge className={platformConfig.color}>{platformConfig.label}</Badge>
              </div>
            </div>
            
            {/* Time Display */}
            <div className="bg-amber-50 rounded-lg p-3 mt-3">
              <div className="flex items-center gap-2 text-amber-800">
                <Clock size={16} />
                <span className="font-semibold">
                  {meeting.local_time?.formatted || meeting.scheduled_time}
                </span>
              </div>
              <p className="text-xs text-amber-600 mt-1 flex items-center gap-1">
                <Globe size={12} />
                Your local time ({meeting.local_time?.timezone_abbr || 'UTC'})
              </p>
            </div>
            
            {/* Quick Info */}
            <div className="flex items-center gap-4 mt-3 text-sm text-slate-500">
              <span className="flex items-center gap-1">
                <Clock size={14} /> {meeting.duration_minutes} min
              </span>
              <span className="flex items-center gap-1">
                <Users size={14} /> {acceptedCount}/{totalCount} confirmed
              </span>
            </div>
          </div>
          
          {/* RSVP Status */}
          <div className="text-right">
            <Badge className={rsvpConfig.color}>
              <rsvpConfig.icon size={12} className="mr-1" />
              {rsvpConfig.label}
            </Badge>
          </div>
        </div>
      </div>
      
      {/* Quick RSVP Buttons */}
      {myStatus === 'pending' && (
        <div className="px-4 py-3 bg-slate-50 border-t border-slate-100 flex gap-2" onClick={e => e.stopPropagation()}>
          <Button 
            size="sm" 
            variant="outline" 
            onClick={() => onRSVP(meeting.id, 'accepted')}
            className="flex-1 text-green-600 hover:bg-green-50"
          >
            <Check size={14} className="mr-1" /> Accept
          </Button>
          <Button 
            size="sm" 
            variant="outline" 
            onClick={() => onRSVP(meeting.id, 'tentative')}
            className="flex-1 text-amber-600 hover:bg-amber-50"
          >
            <Question size={14} className="mr-1" /> Maybe
          </Button>
          <Button 
            size="sm" 
            variant="outline" 
            onClick={() => onRSVP(meeting.id, 'declined')}
            className="flex-1 text-red-600 hover:bg-red-50"
          >
            <X size={14} className="mr-1" /> Decline
          </Button>
        </div>
      )}
      
      {/* Join Button */}
      {meeting.meeting_link && myStatus === 'accepted' && (
        <div className="px-4 py-3 bg-blue-50 border-t border-blue-100" onClick={e => e.stopPropagation()}>
          <a 
            href={meeting.meeting_link} 
            target="_blank" 
            rel="noopener noreferrer"
            className="flex items-center justify-center gap-2 text-blue-700 font-semibold hover:text-blue-800"
          >
            <VideoCamera size={18} /> Join Meeting
          </a>
        </div>
      )}
    </div>
  );
};

const ScheduleMeetingDialog = ({ open, onOpenChange, roomId, onSuccess }) => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(false);
  const [timezones, setTimezones] = useState([]);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    platform: 'zoom',
    meeting_link: '',
    meeting_password: '',
    scheduled_time: '',
    duration_minutes: 60,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    agenda: [''],
    reminders_enabled: true,
    send_email_invites: true
  });

  useEffect(() => {
    fetchTimezones();
  }, []);

  const fetchTimezones = async () => {
    try {
      const response = await api.get('/timezones');
      setTimezones(response.data.timezones || []);
    } catch (error) {
      console.error('Failed to fetch timezones');
    }
  };

  const addAgendaItem = () => {
    setFormData({ ...formData, agenda: [...formData.agenda, ''] });
  };

  const updateAgendaItem = (index, value) => {
    const newAgenda = [...formData.agenda];
    newAgenda[index] = value;
    setFormData({ ...formData, agenda: newAgenda });
  };

  const removeAgendaItem = (index) => {
    const newAgenda = formData.agenda.filter((_, i) => i !== index);
    setFormData({ ...formData, agenda: newAgenda.length ? newAgenda : [''] });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.scheduled_time) return;
    
    setLoading(true);
    try {
      // Convert local time to ISO string
      const localDate = new Date(formData.scheduled_time);
      const isoTime = localDate.toISOString();
      
      await api.post(`/council-rooms/${roomId}/meetings/schedule`, {
        ...formData,
        scheduled_time: isoTime,
        agenda: formData.agenda.filter(a => a.trim())
      });
      
      toast.success(t('toast.meeting_scheduled_invitations_sent'));
      onOpenChange(false);
      onSuccess();
      setFormData({
        title: '',
        description: '',
        platform: 'zoom',
        meeting_link: '',
        meeting_password: '',
        scheduled_time: '',
        duration_minutes: 60,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        agenda: [''],
        reminders_enabled: true,
        send_email_invites: true
      });
    } catch (error) {
      toast.error(t('toast.failed_to_schedule_meeting'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Calendar size={24} className="text-blue-600" />
            Schedule Meeting
          </DialogTitle>
        </DialogHeader>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Label>Meeting Title *</Label>
            <Input
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder={t('meetings.titlePlaceholder')}
              required
            />
          </div>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>Date & Time *</Label>
              <Input
                type="datetime-local"
                value={formData.scheduled_time}
                onChange={(e) => setFormData({ ...formData, scheduled_time: e.target.value })}
                required
              />
            </div>
            <div>
              <Label>{t('meetings.duration')}</Label>
              <Select 
                value={String(formData.duration_minutes)} 
                onValueChange={(v) => setFormData({ ...formData, duration_minutes: Number(v) })}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="15">{t('meetings.minutes15')}</SelectItem>
                  <SelectItem value="30">{t('meetings.minutes30')}</SelectItem>
                  <SelectItem value="45">{t('meetings.minutes45')}</SelectItem>
                  <SelectItem value="60">{t('meetings.hour1')}</SelectItem>
                  <SelectItem value="90">{t('meetings.hours1_5')}</SelectItem>
                  <SelectItem value="120">{t('meetings.hours2')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          
          <div>
            <Label>{t('meetings.yourTimezone')}</Label>
            <Select 
              value={formData.timezone} 
              onValueChange={(v) => setFormData({ ...formData, timezone: v })}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {timezones.map(tz => (
                  <SelectItem key={tz.value} value={tz.value}>{tz.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>{t('meetings.platform')}</Label>
              <Select 
                value={formData.platform} 
                onValueChange={(v) => setFormData({ ...formData, platform: v })}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="zoom">{t('meetings.platformZoom')}</SelectItem>
                  <SelectItem value="google_meet">{t('meetings.platformGoogleMeet')}</SelectItem>
                  <SelectItem value="microsoft_teams">{t('meetings.platformMsTeams')}</SelectItem>
                  <SelectItem value="webex">{t('meetings.platformWebex')}</SelectItem>
                  <SelectItem value="other">{t('meetings.platformOther')}</SelectItem>
                  <SelectItem value="in_person">{t('meetings.platformInPerson')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>{t('meetings.meetingLink')}</Label>
              <Input
                value={formData.meeting_link}
                onChange={(e) => setFormData({ ...formData, meeting_link: e.target.value })}
                placeholder={t('meetings.linkPlaceholder')}
              />
            </div>
          </div>
          
          {/* Agenda */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <Label>{t('meetings.agenda')}</Label>
              <Button type="button" variant="ghost" size="sm" onClick={addAgendaItem}>
                <Plus size={14} /> Add Item
              </Button>
            </div>
            <div className="space-y-2">
              {formData.agenda.map((item, i) => (
                <div key={`agenda-${i}-${item.substring(0, 10)}`} className="flex gap-2">
                  <Input
                    value={item}
                    onChange={(e) => updateAgendaItem(i, e.target.value)}
                    placeholder={`Agenda item ${i + 1}`}
                  />
                  {formData.agenda.length > 1 && (
                    <Button type="button" variant="ghost" size="sm" onClick={() => removeAgendaItem(i)}>
                      <X size={14} />
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>
          
          <div>
            <Label>{t('meetings.description')}</Label>
            <Textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder={t('meetings.detailsPlaceholder')}
              rows={2}
            />
          </div>
          
          {/* Notification Options */}
          <div className="bg-slate-50 rounded-lg p-3 space-y-2">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.send_email_invites}
                onChange={(e) => setFormData({ ...formData, send_email_invites: e.target.checked })}
                className="rounded"
              />
              <EnvelopeSimple size={16} className="text-slate-500" />
              <span className="text-sm text-slate-700">Send email invitations</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.reminders_enabled}
                onChange={(e) => setFormData({ ...formData, reminders_enabled: e.target.checked })}
                className="rounded"
              />
              <Bell size={16} className="text-slate-500" />
              <span className="text-sm text-slate-700">Send reminders (1 day, 1 hour, 15 min before)</span>
            </label>
          </div>
          
          <Button type="submit" className="w-full btn-primary" disabled={loading}>
            {loading ? 'Scheduling...' : 'Schedule Meeting'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const MeetingDetailDialog = ({ open, onOpenChange, meeting, currentUserId, canManage, onRSVP, onSendReminder, onCancel }) => {
  if (!meeting) return null;
  
  const platformConfig = PLATFORM_CONFIG[meeting.platform] || PLATFORM_CONFIG.other;
  const PlatformIcon = platformConfig.icon;
  const isOrganizer = meeting.organizer_id === currentUserId;
  
  const copyLink = () => {
    navigator.clipboard.writeText(meeting.meeting_link);
    toast.success(t('toast.link_copied'));
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{meeting.title}</DialogTitle>
        </DialogHeader>
        
        <div className="space-y-4">
          {/* Time Display */}
          <div className="bg-amber-50 rounded-lg p-4">
            <div className="flex items-center gap-2 text-amber-800 text-lg font-semibold">
              <Clock size={20} />
              {meeting.local_time?.formatted || meeting.scheduled_time}
            </div>
            <p className="text-sm text-amber-600 mt-1 flex items-center gap-1">
              <Globe size={14} />
              Your local time ({meeting.local_time?.timezone_abbr || 'UTC'}) • {meeting.duration_minutes} minutes
            </p>
          </div>
          
          {/* Platform & Link */}
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-lg ${platformConfig.color} flex items-center justify-center`}>
              <PlatformIcon size={20} />
            </div>
            <div className="flex-1">
              <p className="font-medium text-slate-900">{platformConfig.label}</p>
              {meeting.meeting_link && (
                <div className="flex items-center gap-2">
                  <a 
                    href={meeting.meeting_link} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="text-sm text-blue-600 hover:underline truncate max-w-[200px]"
                  >
                    {meeting.meeting_link}
                  </a>
                  <Button variant="ghost" size="sm" onClick={copyLink}>
                    <Copy size={14} />
                  </Button>
                </div>
              )}
            </div>
            {meeting.meeting_link && (
              <a href={meeting.meeting_link} target="_blank" rel="noopener noreferrer">
                <Button className="btn-primary">
                  <VideoCamera size={16} className="mr-1" /> Join
                </Button>
              </a>
            )}
          </div>
          
          {/* Agenda */}
          {meeting.agenda?.length > 0 && (
            <div>
              <h4 className="font-medium text-slate-900 mb-2">Agenda</h4>
              <ul className="space-y-1">
                {meeting.agenda.map((item, i) => (
                  <li key={`agenda-view-${i}-${item.substring(0, 15)}`} className="flex items-start gap-2 text-sm text-slate-600">
                    <span className="w-5 h-5 rounded-full bg-slate-200 text-slate-600 flex items-center justify-center text-xs flex-shrink-0">
                      {i + 1}
                    </span>
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}
          
          {/* Attendees with Local Times */}
          <div>
            <h4 className="font-medium text-slate-900 mb-2">Attendees ({meeting.attendees?.length})</h4>
            <div className="space-y-2 max-h-[200px] overflow-y-auto">
              {meeting.attendees_with_times?.map((attendee, i) => {
                const attStatus = meeting.attendees?.find(a => a.user_id === attendee.user_id)?.status || 'pending';
                const rsvpConfig = RSVP_CONFIG[attStatus];
                
                return (
                  <div key={i} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                    <div>
                      <p className="text-sm font-medium text-slate-800">{attendee.name}</p>
                      <p className="text-xs text-slate-500 flex items-center gap-1">
                        <Globe size={10} />
                        {attendee.local_time?.formatted} ({attendee.timezone})
                      </p>
                    </div>
                    <Badge className={rsvpConfig.color}>
                      <rsvpConfig.icon size={10} className="mr-1" />
                      {rsvpConfig.label}
                    </Badge>
                  </div>
                );
              })}
            </div>
          </div>
          
          {/* Actions */}
          <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-200">
            {(isOrganizer || canManage) && (
              <>
                <Button variant="outline" size="sm" onClick={() => onSendReminder(meeting.id)}>
                  <Bell size={14} className="mr-1" /> Send Reminder
                </Button>
                <Button variant="outline" size="sm" className="text-red-600 hover:bg-red-50" onClick={() => onCancel(meeting.id)}>
                  <Trash size={14} className="mr-1" /> Cancel Meeting
                </Button>
              </>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default MeetingScheduler;
