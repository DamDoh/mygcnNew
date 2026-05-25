import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { format, parseISO } from 'date-fns';
import {
  Plus, Calendar, Clock, MapPin, Video, Users, FloppyDisk as Save, PaperPlaneTilt, ArrowUp, ArrowDown,
  Trash, PencilSimple as Edit, X, Check, DotsSixVertical as GripVertical
} from '@phosphor-icons/react';
import { eventsAPI } from '../../lib/api';
import { Card } from '../ui/card';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Badge } from '../ui/badge';
import { toast } from 'sonner';
import { SessionCard } from './SessionCard';
import { ActivityCard } from './ActivityCard';
import { CalendarView } from './CalendarView';

export function EventScheduleManager({ event, schedule, onScheduleUpdate }) {
  const { t } = useTranslation();
  const [activeTab, setActiveTab] = useState('sessions');
  const [sessions, setSessions] = useState(schedule?.sessions || []);
  const [activities, setActivities] = useState(schedule?.activities || []);
  const [timings, setTimings] = useState(schedule?.timings || []);
  const [isPublished, setIsPublished] = useState(schedule?.schedule_published || false);
  const [loading, setLoading] = useState(false);
  const [editingSession, setEditingSession] = useState(null);
  const [editingActivity, setEditingActivity] = useState(null);
  const [showAddSession, setShowAddSession] = useState(false);
  const [showAddActivity, setShowAddActivity] = useState(false);
  const [selectedDate, setSelectedDate] = useState(null);

  // Form state for new/edit session
  const [sessionForm, setSessionForm] = useState({
    id: '',
    title: '',
    description: '',
    starts_at: '',
    ends_at: '',
    location: '',
    session_type: 'presentation',
    is_break: false,
    color_code: '',
    speakers: [],
    max_attendees: '',
    registration_required: false,
    is_recurring: false,
    recurrence_type: 'daily',
    recurrence_end_date: '',
    recurrence_count: 10
  });

  // Form state for new/edit activity
  const [activityForm, setActivityForm] = useState({
    id: '',
    title: '',
    description: '',
    starts_at: '',
    ends_at: '',
    activity_type: 'discussion',
    facilitator_id: '',
    location: '',
    materials_needed: '',
    outcome_expected: ''
  });

  const isOrganizer = event?.organizer_id === event?.userId || event?.is_organizer;

  // Generate unique ID
  const generateId = () => `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

  // Reset session form
  const resetSessionForm = () => {
    setSessionForm({
      id: '',
      title: '',
      description: '',
      starts_at: '',
      ends_at: '',
      location: '',
      session_type: 'presentation',
      is_break: false,
      color_code: '',
      speakers: [],
      max_attendees: '',
      registration_required: false,
      is_recurring: false,
      recurrence_type: 'daily',
      recurrence_end_date: '',
      recurrence_count: 10
    });
    setEditingSession(null);
  };

  // Reset activity form
  const resetActivityForm = () => {
    setActivityForm({
      id: '',
      title: '',
      description: '',
      starts_at: '',
      ends_at: '',
      activity_type: 'discussion',
      facilitator_id: '',
      location: '',
      materials_needed: '',
      outcome_expected: ''
    });
    setEditingActivity(null);
  };

  // Handle session save
  const handleSaveSession = async () => {
    if (!sessionForm.title || !sessionForm.starts_at || !sessionForm.ends_at) {
      toast.error(t('events.schedule.fillRequired'));
      return;
    }

    setLoading(true);
    try {
      const sessionData = {
        ...sessionForm,
        max_attendees: sessionForm.max_attendees ? parseInt(sessionForm.max_attendees) : null,
        speakers: Array.isArray(sessionForm.speakers) ? sessionForm.speakers : []
      };

      let result;
      if (editingSession) {
        result = await eventsAPI.updateSession(event.id, editingSession.id, sessionData);
      } else {
        result = await eventsAPI.addSession(event.id, sessionData);
      }

      // Refresh schedule
      const scheduleRes = await eventsAPI.getSchedule(event.id);
      setSessions(scheduleRes.data.sessions || []);
      setActivities(scheduleRes.data.activities || []);
      setIsPublished(scheduleRes.data.schedule_published);

      resetSessionForm();
      setShowAddSession(false);
      toast.success(editingSession ? t('events.schedule.toasts.updated', { item: t('events.schedule.session.title') }) : t('events.schedule.toasts.added', { item: t('events.schedule.session.title') }));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('events.schedule.failedSaveSession'));
    } finally {
      setLoading(false);
    }
  };

  // Handle activity save
  const handleSaveActivity = async () => {
    if (!activityForm.title || !activityForm.starts_at || !activityForm.ends_at) {
      toast.error(t('events.schedule.fillRequired'));
      return;
    }

    setLoading(true);
    try {
      const activityData = {
        ...activityForm,
        materials_needed: activityForm.materials_needed.split(',').map(m => m.trim()).filter(Boolean)
      };

      let result;
      if (editingActivity) {
        result = await eventsAPI.updateActivity(event.id, editingActivity.id, activityData);
      } else {
        result = await eventsAPI.addActivity(event.id, activityData);
      }

      // Refresh schedule
      const scheduleRes = await eventsAPI.getSchedule(event.id);
      setSessions(scheduleRes.data.sessions || []);
      setActivities(scheduleRes.data.activities || []);
      setIsPublished(scheduleRes.data.schedule_published);

      resetActivityForm();
      setShowAddActivity(false);
      toast.success(editingActivity ? t('events.schedule.toasts.updated', { item: t('events.schedule.activity.title') }) : t('events.schedule.toasts.added', { item: t('events.schedule.activity.title') }));
    } catch (error) {
      toast.error(error.response?.data?.detail || t('events.schedule.failedSaveActivity'));
    } finally {
      setLoading(false);
    }
  };

  // Handle delete session
  const handleDeleteSession = async (sessionId) => {
    if (!confirm(t('events.schedule.deleteConfirmSession'))) return;
    setLoading(true);
    try {
      await eventsAPI.deleteSession(event.id, sessionId);
      const scheduleRes = await eventsAPI.getSchedule(event.id);
      setSessions(scheduleRes.data.sessions || []);
      toast.success(t('events.schedule.sessionDeleted'));
    } catch (error) {
      toast.error(t('events.schedule.deleteFailed', { item: t('events.schedule.session.title') }));
    } finally {
      setLoading(false);
    }
  };

  // Handle delete activity
  const handleDeleteActivity = async (activityId) => {
    if (!confirm('Are you sure you want to delete this activity?')) return;
    setLoading(true);
    try {
      await eventsAPI.deleteActivity(event.id, activityId);
      const scheduleRes = await eventsAPI.getSchedule(event.id);
      setActivities(scheduleRes.data.activities || []);
      toast.success(t('events.schedule.toasts.deleted', { item: t('events.schedule.activity.title') }));
    } catch (error) {
      toast.error(t('events.schedule.toasts.deleteFailed'));
    } finally {
      setLoading(false);
    }
  };

   // Handle publish/unpublish
   const handlePublishToggle = async () => {
     setLoading(true);
     try {
       if (isPublished) {
         await eventsAPI.unpublishSchedule(event.id);
         setIsPublished(false);
         toast.success(t('events.schedule.publishedSuccess'));
       } else {
         await eventsAPI.publishSchedule(event.id);
         setIsPublished(true);
         toast.success(t('events.schedule.publishedSuccess'));
       }
     } catch (error) {
       toast.error(error.response?.data?.detail || t('events.schedule.toasts.publishFailed'));
     } finally {
       setLoading(false);
     }
   };

  // Handle reorder
  const handleReorder = async (itemType, newOrder) => {
    setLoading(true);
    try {
      await eventsAPI.reorderSchedule(event.id, {
        item_type: itemType,
        item_ids: newOrder
      });
      // Update local state
       if (itemType === 'sessions') {
         setSessions(prev => {
           const map = new Map(prev.map(s => [s.id, s]));
           return newOrder.map(id => map.get(id)).filter(Boolean);
         });
       } else if (itemType === 'activities') {
         setActivities(prev => {
           const map = new Map(prev.map(a => [a.id, a]));
           return newOrder.map(id => map.get(id)).filter(Boolean);
         });
       }
       const itemName = itemType === 'sessions' 
         ? t('events.schedule.session.title')
         : t('events.schedule.activity.title');
       toast.success(t('events.schedule.toasts.reordered', { items: itemName }));
     } catch (error) {
       toast.error(t('events.schedule.toasts.reorderFailed'));
    } finally {
      setLoading(false);
    }
  };

  // Simple drag and drop using up/down buttons
  const moveItem = (array, setArray, index, direction) => {
    const newArray = [...array];
    const temp = newArray[index];
    newArray[index] = newArray[index + direction];
    newArray[index + direction] = temp;
    setArray(newArray);
  };

   return (
     <div className="event-schedule-manager space-y-6">
       {/* Header with publish button */}
       <div className="flex items-center justify-between">
         <div>
           <h3 className="text-lg font-semibold">{t('events.schedule.title')}</h3>
           <p className="text-sm text-slate-500">
             {isPublished ? `✓ ${t('events.schedule.published')}` : t('events.schedule.draft')}
           </p>
         </div>
         <Button
           onClick={handlePublishToggle}
           variant={isPublished ? 'outline' : 'default'}
           disabled={loading || (sessions.length === 0 && activities.length === 0)}
         >
           {isPublished ? (
             <>
               <X size={16} className="mr-2" />
               {t('events.schedule.unpublish')}
             </>
           ) : (
             <>
               <PaperPlaneTilt size={16} className="mr-2" />
               {t('events.schedule.publish')}
             </>
           )}
         </Button>
       </div>

       {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
         <TabsList>
           <TabsTrigger value="sessions">
             {t('events.schedule.session.title')} ({sessions.length})
           </TabsTrigger>
           <TabsTrigger value="activities">
             {t('events.schedule.activity.title')} ({activities.length})
           </TabsTrigger>
           <TabsTrigger value="calendar">
             {t('events.schedule.calendar.month')}
           </TabsTrigger>
         </TabsList>

         {/* Sessions Tab */}
         <TabsContent value="sessions" className="space-y-4">
           <div className="flex justify-end">
             <Button onClick={() => { resetSessionForm(); setShowAddSession(true); }}>
               <Plus size={16} className="mr-2" />
               {t('events.schedule.addSession')}
             </Button>
           </div>

           {/* Session List with Reordering */}
           <div className="space-y-2">
             {sessions.map((session, index) => (
               <div key={session.id} className="flex items-start gap-2">
                 <div className="flex flex-col gap-1 py-2">
                   <Button
                     variant="ghost"
                     size="sm"
                     disabled={index === 0}
                     onClick={() => {
                       moveItem(sessions, setSessions, index, -1);
                       setTimeout(() => handleReorder('sessions', sessions.map(s => s.id)), 100);
                     }}
                   >
                     <ArrowUp size={14} />
                   </Button>
                   <Button
                     variant="ghost"
                     size="sm"
                     disabled={index === sessions.length - 1}
                     onClick={() => {
                       moveItem(sessions, setSessions, index, 1);
                       setTimeout(() => handleReorder('sessions', sessions.map(s => s.id)), 100);
                     }}
                   >
                     <ArrowDown size={14} />
                   </Button>
                 </div>
                 <div className="flex-grow">
                   <SessionCard
                     session={session}
                     event={event}
                     isOrganizer={isOrganizer}
                     onEdit={setEditingSession}
                     onDelete={handleDeleteSession}
                   />
                 </div>
               </div>
             ))}
             {sessions.length === 0 && (
               <div className="text-center py-8 text-slate-500">
                 {t('events.schedule.empty')}
               </div>
             )}
           </div>
         </TabsContent>

         {/* Activities Tab */}
         <TabsContent value="activities" className="space-y-4">
          <div className="flex justify-end">
            <Button onClick={() => { resetActivityForm(); setShowAddActivity(true); }}>
              <Plus size={16} className="mr-2" />
              {t('events.schedule.addActivity')}
            </Button>
          </div>

          <div className="space-y-2">
            {activities.map((activity, index) => (
              <div key={activity.id} className="flex items-start gap-2">
                <div className="flex flex-col gap-1 py-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={index === 0}
                    onClick={() => {
                      moveItem(activities, setActivities, index, -1);
                      setTimeout(() => handleReorder('activities', activities.map(a => a.id)), 100);
                    }}
                  >
                    <ArrowUp size={14} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={index === activities.length - 1}
                    onClick={() => {
                      moveItem(activities, setActivities, index, 1);
                      setTimeout(() => handleReorder('activities', activities.map(a => a.id)), 100);
                    }}
                  >
                    <ArrowDown size={14} />
                  </Button>
                </div>
                <div className="flex-grow">
                  <ActivityCard
                    activity={activity}
                    isOrganizer={isOrganizer}
                    onEdit={setEditingActivity}
                    onDelete={handleDeleteActivity}
                  />
                </div>
              </div>
            ))}
            {activities.length === 0 && (
              <div className="text-center py-8 text-slate-500">
                {t('events.schedule.emptyActivities')}
              </div>
            )}
          </div>
        </TabsContent>

        {/* Calendar Tab */}
        <TabsContent value="calendar">
          <CalendarView
            events={[
              ...sessions.map(s => ({ ...s, color_code: s.color_code })),
              ...activities.map(a => ({ ...a, color_code: a.color_code }))
            ]}
            selectedDate={selectedDate}
            onDateClick={setSelectedDate}
          />
        </TabsContent>
      </Tabs>

      {/* Add/Edit Session Dialog */}
      {showAddSession && (
        <SessionFormDialog
          session={editingSession || sessionForm}
          onClose={() => { setShowAddSession(false); resetSessionForm(); }}
          onSave={handleSaveSession}
          isLoading={loading}
          setFormData={setSessionForm}
        />
      )}

      {/* Add/Edit Activity Dialog */}
      {showAddActivity && (
        <ActivityFormDialog
          activity={editingActivity || activityForm}
          onClose={() => { setShowAddActivity(false); resetActivityForm(); }}
          onSave={handleSaveActivity}
          isLoading={loading}
          setFormData={setActivityForm}
        />
      )}
    </div>
  );
}

// Session Form Dialog Component
function SessionFormDialog({ session, onClose, onSave, isLoading, setFormData }) {
  const isEditing = !!session.id;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6">
        <div className="flex items-center justify-between mb-4">
           <h2 className="text-xl font-bold">
             {isEditing ? t('events.schedule.editSession') : t('events.schedule.addSession')}
           </h2>
           <Button variant="ghost" size="sm" onClick={onClose}>
             <X size={20} />
           </Button>
         </div>

        <div className="space-y-4">
          <div>
            <Label htmlFor="title">{t('events.schedule.session.title')} *</Label>
            <Input
              id="title"
              value={session.title}
              onChange={(e) => setFormData(prev => ({ ...prev, title: e.target.value }))}
              placeholder={t('events.schedule.session.titlePlaceholder')}
            />
          </div>

          <div>
            <Label htmlFor="description">{t('events.schedule.session.description')}</Label>
            <Textarea
              id="description"
              value={session.description || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              placeholder={t('events.schedule.session.descriptionPlaceholder')}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="starts_at">{t('events.schedule.session.startTime')} *</Label>
              <Input
                id="starts_at"
                type="datetime-local"
                value={session.starts_at ? format(parseISO(session.starts_at), "yyyy-MM-dd'T'HH:mm") : ''}
                onChange={(e) => setFormData(prev => ({ ...prev, starts_at: new Date(e.target.value).toISOString() }))}
              />
            </div>
            <div>
              <Label htmlFor="ends_at">{t('events.schedule.session.endTime')} *</Label>
              <Input
                id="ends_at"
                type="datetime-local"
                value={session.ends_at ? format(parseISO(session.ends_at), "yyyy-MM-dd'T'HH:mm") : ''}
                onChange={(e) => setFormData(prev => ({ ...prev, ends_at: new Date(e.target.value).toISOString() }))}
              />
            </div>
          </div>

          <div>
            <Label htmlFor="location">{t('events.schedule.session.location')}</Label>
            <Input
              id="location"
              value={session.location || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, location: e.target.value }))}
              placeholder={t('events.schedule.session.locationPlaceholder')}
            />
          </div>

          <div>
            <Label htmlFor="session_type">{t('events.schedule.session.type')}</Label>
            <Select
              value={session.session_type || 'presentation'}
              onValueChange={(value) => setFormData(prev => ({ ...prev, session_type: value }))}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="presentation">{t('events.schedule.session.types.presentation')}</SelectItem>
                <SelectItem value="workshop">{t('events.schedule.session.types.workshop')}</SelectItem>
                <SelectItem value="panel">{t('events.schedule.session.types.panel')}</SelectItem>
                <SelectItem value="breakout">{t('events.schedule.session.types.breakout')}</SelectItem>
                <SelectItem value="networking">{t('events.schedule.session.types.networking')}</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is_break"
              checked={session.is_break || false}
              onChange={(e) => setFormData(prev => ({ ...prev, is_break: e.target.checked }))}
              className="rounded"
            />
            <Label htmlFor="is_break">{t('events.schedule.session.isBreak')}</Label>
          </div>

          {/* Recurrence Section */}
          <div className="border-t border-slate-200 pt-4 mt-4">
            <div className="flex items-center gap-2 mb-3">
              <input
                type="checkbox"
                id="is_recurring"
                checked={session.is_recurring || false}
                onChange={(e) => setFormData(prev => ({ ...prev, is_recurring: e.target.checked }))}
                className="rounded"
              />
              <Label htmlFor="is_recurring" className="font-medium">
                {t('events.schedule.session.recurring')}
              </Label>
            </div>
            
            {session.is_recurring && (
              <div className="ml-6 space-y-4">
                <div>
                  <Label htmlFor="recurrence_type">{t('events.schedule.session.recurrenceType')}</Label>
                  <Select
                    value={session.recurrence_type || 'daily'}
                    onValueChange={(value) => setFormData(prev => ({ ...prev, recurrence_type: value }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="daily">{t('events.schedule.session.recurrenceTypes.daily')}</SelectItem>
                      <SelectItem value="weekly">{t('events.schedule.session.recurrenceTypes.weekly')}</SelectItem>
                      <SelectItem value="monthly">{t('events.schedule.session.recurrenceTypes.monthly')}</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>{t('events.schedule.session.recurrenceEnd')}</Label>
                    <Select
                      value={session.recurrence_end_date || session.recurrence_count ? 'onDate' : 'never'}
                      onValueChange={(value) => {
                        if (value === 'never') {
                          setFormData(prev => ({ ...prev, recurrence_end_date: null, recurrence_count: null }));
                        } else if (value === 'onDate') {
                          setFormData(prev => ({ ...prev, recurrence_end_date: session.recurrence_end_date || session.starts_at?.split('T')[0], recurrence_count: null }));
                        } else {
                          setFormData(prev => ({ ...prev, recurrence_count: session.recurrence_count || 10, recurrence_end_date: null }));
                        }
                      }}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="never">{t('events.schedule.session.recurrenceEndTypes.never')}</SelectItem>
                        <SelectItem value="onDate">{t('events.schedule.session.recurrenceEndTypes.onDate')}</SelectItem>
                        <SelectItem value="afterCount">{t('events.schedule.session.recurrenceEndTypes.afterCount')}</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  
                  {(session.recurrence_end_date || (session.recurrence_count && session.recurrence_count > 0)) && (
                    <div>
                      <Label>
                        {session.recurrence_end_date ? t('events.schedule.session.recurrenceEndDate') : t('events.schedule.session.recurrenceCount')}
                      </Label>
                      {session.recurrence_end_date ? (
                        <Input
                          type="date"
                          value={session.recurrence_end_date}
                          onChange={(e) => setFormData(prev => ({ ...prev, recurrence_end_date: e.target.value }))}
                        />
                      ) : (
                        <Input
                          type="number"
                          min="1"
                          value={session.recurrence_count || 10}
                          onChange={(e) => setFormData(prev => ({ ...prev, recurrence_count: parseInt(e.target.value) || 10 }))}
                        />
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="max_attendees">{t('events.schedule.session.maxAttendees')}</Label>
              <Input
                id="max_attendees"
                type="number"
                value={session.max_attendees || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, max_attendees: e.target.value }))}
                placeholder=""
              />
            </div>
            <div className="flex items-center gap-2 mt-6">
              <input
                type="checkbox"
                id="registration_required"
                checked={session.registration_required || false}
                onChange={(e) => setFormData(prev => ({ ...prev, registration_required: e.target.checked }))}
                className="rounded"
              />
              <Label htmlFor="registration_required">{t('events.schedule.session.registrationRequired')}</Label>
            </div>
          </div>

          <div>
            <Label htmlFor="color_code">{t('events.schedule.session.colorCode')}</Label>
            <Input
              id="color_code"
              value={session.color_code || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, color_code: e.target.value }))}
              placeholder="#3b82f6"
            />
          </div>
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <Button variant="outline" onClick={onClose}>
            {t('events.schedule.dialog.cancel')}
          </Button>
          <Button onClick={onSave} disabled={isLoading}>
            <Check size={16} className="mr-2" />
            {isEditing ? t('events.schedule.dialog.updateSession') : t('events.schedule.dialog.addSession')}
          </Button>
        </div>
      </Card>
    </div>
  );
}

// Activity Form Dialog Component
function ActivityFormDialog({ activity, onClose, onSave, isLoading, setFormData }) {
  const isEditing = !!activity.id;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6">
        <div className="flex items-center justify-between mb-4">
           <h2 className="text-xl font-bold">
             {isEditing ? t('events.schedule.editActivity') : t('events.schedule.addActivity')}
           </h2>
           <Button variant="ghost" size="sm" onClick={onClose}>
             <X size={20} />
           </Button>
         </div>

        <div className="space-y-4">
          <div>
            <Label htmlFor="title">{t('events.schedule.activity.title')} *</Label>
            <Input
              id="title"
              value={activity.title}
              onChange={(e) => setFormData(prev => ({ ...prev, title: e.target.value }))}
              placeholder={t('events.schedule.activity.titlePlaceholder')}
            />
          </div>

          <div>
            <Label htmlFor="description">{t('events.schedule.activity.description')}</Label>
            <Textarea
              id="description"
              value={activity.description || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              placeholder={t('events.schedule.activity.descriptionPlaceholder')}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="starts_at">{t('events.schedule.activity.startTime')} *</Label>
              <Input
                id="starts_at"
                type="datetime-local"
                value={activity.starts_at ? format(parseISO(activity.starts_at), "yyyy-MM-dd'T'HH:mm") : ''}
                onChange={(e) => setFormData(prev => ({ ...prev, starts_at: new Date(e.target.value).toISOString() }))}
              />
            </div>
            <div>
              <Label htmlFor="ends_at">{t('events.schedule.activity.endTime')} *</Label>
              <Input
                id="ends_at"
                type="datetime-local"
                value={activity.ends_at ? format(parseISO(activity.ends_at), "yyyy-MM-dd'T'HH:mm") : ''}
                onChange={(e) => setFormData(prev => ({ ...prev, ends_at: new Date(e.target.value).toISOString() }))}
              />
            </div>
          </div>

          <div>
            <Label htmlFor="location">{t('events.schedule.activity.location')}</Label>
            <Input
              id="location"
              value={activity.location || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, location: e.target.value }))}
              placeholder=""
            />
          </div>

          <div>
            <Label htmlFor="activity_type">{t('events.schedule.activity.type')}</Label>
            <Select
              value={activity.activity_type || 'discussion'}
              onValueChange={(value) => setFormData(prev => ({ ...prev, activity_type: value }))}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="discussion">{t('events.schedule.activity.types.discussion')}</SelectItem>
                <SelectItem value="exercise">{t('events.schedule.activity.types.exercise')}</SelectItem>
                <SelectItem value="Q&A">{t('events.schedule.activity.types.qanda')}</SelectItem>
                <SelectItem value="networking">{t('events.schedule.activity.types.networking')}</SelectItem>
                <SelectItem value="presentation">{t('events.schedule.activity.types.presentation')}</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div>
            <Label htmlFor="materials_needed">{t('events.schedule.activity.materials')}</Label>
            <Input
              id="materials_needed"
              value={activity.materials_needed || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, materials_needed: e.target.value }))}
              placeholder=""
            />
          </div>

          <div>
            <Label htmlFor="outcome_expected">{t('events.schedule.activity.outcome')}</Label>
            <Input
              id="outcome_expected"
              value={activity.outcome_expected || ''}
              onChange={(e) => setFormData(prev => ({ ...prev, outcome_expected: e.target.value }))}
              placeholder=""
            />
          </div>
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <Button variant="outline" onClick={onClose}>
            {t('events.schedule.dialog.cancel')}
          </Button>
          <Button onClick={onSave} disabled={isLoading}>
            <Check size={16} className="mr-2" />
            {isEditing ? t('events.schedule.dialog.updateActivity') : t('events.schedule.dialog.addActivity')}
          </Button>
        </div>
      </Card>
    </div>
  );
}
