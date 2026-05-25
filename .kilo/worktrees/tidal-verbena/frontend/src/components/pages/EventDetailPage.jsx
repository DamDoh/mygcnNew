import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { eventsAPI, paymentsAPI, ticketsAPI } from '../../lib/api';
import { formatDate, formatCurrency, EVENT_TYPES, SECTORS } from '../../lib/utils';
import { generateGoogleCalendarUrl, generateOutlookCalendarUrl, downloadICSFile } from '../../lib/calendar';
import { Navigation } from '../common/Navigation';
import { SectorBadge } from '../common/SectorBadge';
import { UserAvatar } from '../common/UserAvatar';
import { TicketQRCode } from '../common/TicketQRCode';
import { ImageCropper } from '../common/ImageCropper';
import { ImageLightbox } from '../common/ImageLightbox';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Badge } from '../ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { EventScheduleViewer } from '../events/EventScheduleViewer';
import { EventScheduleManager } from '../events/EventScheduleManager';
import { useSwipeToGoBack } from '../../hooks/useSwipeToGoBack';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import { useRealtimeWebSocket } from '../../lib/useRealtimeWebSocket';
import {
  ArrowLeft,
  Calendar,
  MapPin,
  Users,
  Video,
  Clock,
  Ticket,
  CheckCircle,
  Lightning,
  ShieldCheck,
  Plus,
  CalendarPlus,
  GoogleLogo,
  MicrosoftOutlookLogo,
  DownloadSimple,
  CaretDown,
  ShareNetwork,
  Globe,
  UsersThree,
  Image as ImageIcon,
  Upload,
  Eye,
  X
} from '@phosphor-icons/react';

const EventDetailPage = () => {
  const { t } = useTranslation();
  const { eventId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const [event, setEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [purchasing, setPurchasing] = useState(false);
  const [selectedTier, setSelectedTier] = useState(null);
  const [myTicket, setMyTicket] = useState(null);
  const [shareDialogOpen, setShareDialogOpen] = useState(false);
  const [waitlistStatus, setWaitlistStatus] = useState(null);
  const [joiningWaitlist, setJoiningWaitlist] = useState(false);
  const [schedule, setSchedule] = useState(null);
  const [scheduleLoading, setScheduleLoading] = useState(false);
  
  // Image upload states
  const [selectedFile, setSelectedFile] = useState(null);
  const [showCropper, setShowCropper] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadType, setUploadType] = useState('cover'); // 'cover' or 'gallery'
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [lightboxIndex, setLightboxIndex] = useState(0);

  const sessionId = searchParams.get('session_id');

  // WebSocket real-time schedule updates
  const { uiState } = useRealtimeWebSocket({
    onSchedulePublished: (data) => {
      if (data.event_id === eventId) {
        toast.success(t('toast.schedulePublished'));
        fetchSchedule();
        fetchEvent(); // Refetch event to update published flag
      }
    },
    onScheduleUpdated: (data) => {
      if (data.event_id === eventId) {
        toast.info(t('toast.scheduleUpdated'));
        fetchSchedule();
      }
    },
    onSessionChange: (data) => {
      if (data.event_id === eventId) {
        fetchSchedule();
      }
    },
    onActivityChange: (data) => {
      if (data.event_id === eventId) {
        fetchSchedule();
      }
    },
    onTimingChange: (data) => {
      if (data.event_id === eventId) {
        fetchSchedule();
      }
    },
  });

  useEffect(() => {
    fetchEvent();
    fetchMyTicket();
    fetchWaitlistStatus();
    fetchSchedule();
  }, [eventId]);

  useEffect(() => {
    if (sessionId) {
      pollPaymentStatus(sessionId);
    }
  }, [sessionId]);

  const fetchEvent = async () => {
    try {
      const response = await eventsAPI.get(eventId);
      setEvent(response.data);
    } catch (error) {
      console.error('Failed to fetch event:', error);
      toast.error(t('toast.eventNotFound'));
      navigate('/events');
    } finally {
      setLoading(false);
    }
  };

  const fetchMyTicket = async () => {
    try {
      const response = await eventsAPI.getMyTicket(eventId);
      setMyTicket(response.data.ticket);
    } catch (error) {
      console.error('Failed to fetch my ticket:', error);
    }
  };

  const fetchWaitlistStatus = async () => {
    try {
      const response = await eventsAPI.getWaitlistStatus(eventId);
      setWaitlistStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch waitlist status:', error);
      setWaitlistStatus(null);
    }
  };

  const fetchSchedule = async () => {
    try {
      const response = await eventsAPI.getSchedule(eventId);
      setSchedule(response.data);
    } catch (error) {
      console.error('Failed to fetch schedule:', error);
    } finally {
      setScheduleLoading(false);
    }
  };

  const handleJoinWaitlist = async () => {
    setJoiningWaitlist(true);
    try {
      await eventsAPI.joinWaitlist(eventId);
      toast.success(t('toast.addedToWaitlist'));
      fetchWaitlistStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_join_waitlist'));
    } finally {
      setJoiningWaitlist(false);
    }
  };

  const handleLeaveWaitlist = async () => {
    try {
      await eventsAPI.leaveWaitlist(eventId);
      toast.success(t('toast.removedFromWaitlist'));
      setWaitlistStatus(null);
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_leave_waitlist'));
    }
  };

  const pollPaymentStatus = async (sessionId, attempts = 0) => {
    if (attempts >= 5) {
      toast.error(t('toast.paymentTimedOut'));
      return;
    }

    try {
      const response = await paymentsAPI.getCheckoutStatus(sessionId);
      if (response.data.payment_status === 'paid') {
        toast.success(t('toast.ticketPurchased'));
        navigate(`/events/${eventId}`, { replace: true });
        fetchEvent();
      } else if (response.data.status === 'expired') {
        toast.error(t('toast.paymentExpired'));
      } else {
        setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), 2000);
      }
    } catch (error) {
      console.error('Payment status check failed:', error);
    }
  };

  const handlePurchaseTicket = async (tier) => {
    setSelectedTier(tier.id);
    setPurchasing(true);
    
    try {
      const response = await paymentsAPI.createCheckoutSession({
        tier_id: tier.id,
        event_id: eventId,
        origin_url: window.location.origin
      });
      
      // Handle free ticket registration
      if (response.data.free_ticket) {
        toast.success(response.data.message || t('toast.free_ticket_registered_successfully'));
        fetchEvent(); // Refresh event data
        fetchMyTicket(); // Refresh ticket status
        setPurchasing(false);
        setSelectedTier(null);
        return;
      }
      
      // Redirect to Stripe checkout for paid tickets
      window.location.href = response.data.url;
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_initiate_purchase'));
      setPurchasing(false);
      setSelectedTier(null);
    }
  };

  // Image upload handlers
  const handleFileSelect = (e, type = 'cover') => {
    const file = e.target.files?.[0];
    if (file) {
      if (!file.type.startsWith('image/')) {
        toast.error(t('common.invalidFileType'));
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        toast.error(t('common.fileTooLarge'));
        return;
      }
      setSelectedFile(file);
      setUploadType(type);
      setShowCropper(true);
    }
  };

  const handleCroppedImage = async (blob) => {
    setShowCropper(false);
    setUploading(true);
    
    try {
      const file = new File([blob], 'event-image.jpg', { type: 'image/jpeg' });
      await eventsAPI.uploadImage(eventId, file, uploadType);
      toast.success(t('success.imageUploaded'));
      fetchEvent();
    } catch (error) {
      toast.error(error.response?.data?.detail || t(t('toast.errors_uploadfailed'), t('toast.failed_to_upload_image')));
    } finally {
      setUploading(false);
      setSelectedFile(null);
    }
  };

  const openLightbox = (index) => {
    setLightboxIndex(index);
    setLightboxOpen(true);
  };

  const getAllImages = () => {
    const images = [];
    if (event?.cover_image) images.push(event.cover_image);
    if (event?.gallery_images) images.push(...event.gallery_images);
    return images;
  };

  // Enable swipe-to-go-back on mobile for event detail pages
  useSwipeToGoBack(true);

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)]">
        <Navigation />
        <div className="max-w-5xl mx-auto px-4 py-8">
          <div className="animate-pulse space-y-6">
            <div className="h-64 bg-slate-200 rounded" />
            <div className="h-8 bg-slate-200 rounded w-3/4" />
            <div className="h-4 bg-slate-100 rounded w-1/2" />
          </div>
        </div>
      </div>
    );
  }

  if (!event) return null;

  const eventTypeInfo = EVENT_TYPES[event.event_type] || { name: event.event_type };
  const isUpcoming = new Date(event.starts_at) > new Date();
  const isOrganizer = event.organizer_id === user?.id;
  const spotsLeft = event.max_attendees - (event.attendees_count || 0);

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="event-detail-page">
      <Navigation />
      
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        {/* Back Button */}
        <button 
          onClick={() => navigate('/events')}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft size={18} />
          <span className="text-sm">{t('events.backToEvents')}</span>
        </button>

        <div className="grid lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Hero */}
            <div 
              className="gcn-card overflow-hidden"
              style={{ 
                background: event.event_type === 'flash_strategy' 
                  ? 'linear-gradient(135deg, #991b1b 0%, #dc2626 100%)'
                  : event.event_type === 'grand_council'
                  ? 'linear-gradient(135deg, #92400e 0%, #d97706 100%)'
                  : 'linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%)'
              }}
            >
              <div className="p-8 text-white">
                <div className="flex items-center gap-3 mb-4">
                  {event.event_type === 'flash_strategy' && (
                    <Lightning size={24} weight="fill" className="text-amber-300" />
                  )}
                  <Badge className="bg-white/20 text-white border-white/30">
                    {eventTypeInfo.name}
                  </Badge>
                  <Badge className="bg-white/20 text-white border-white/30 capitalize">
                    {event.format}
                  </Badge>
                </div>
                
                <h1 className="text-3xl md:text-4xl font-serif font-bold leading-tight">
                  {event.title}
                </h1>
                
                <div className="flex flex-wrap items-center gap-4 mt-6 text-white/80">
                  <span className="flex items-center gap-2">
                    <Calendar size={18} />
                    {formatDate(event.starts_at)}
                  </span>
                  <span className="flex items-center gap-2">
                    <Clock size={18} />
                    {new Date(event.starts_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                  <span className="flex items-center gap-2">
                    {event.format === 'virtual' ? <Video size={18} /> : <MapPin size={18} />}
                    {event.location_name || 'Virtual Event'}
                  </span>
                </div>
              </div>
            </div>

            {/* Description */}
            <div className="gcn-card p-6">
              <h2 className="font-semibold text-slate-900 mb-4">{t('events.aboutEvent')}</h2>
              <p className="text-slate-600 leading-relaxed whitespace-pre-wrap">
                {event.description}
              </p>
              
              {/* Sector Requirements */}
              {event.sector_requirements?.length > 0 && (
                <div className="mt-6 pt-6 border-t border-slate-100">
                  <h3 className="font-medium text-slate-700 mb-3">{t('events.openToSectors')}</h3>
                  <div className="flex flex-wrap gap-2">
                    {event.sector_requirements.map(sector => (
                      <SectorBadge key={sector} sector={sector} showName />
                    ))}
                  </div>
                </div>
              )}
              
              {/* Metric Focus */}
              <div className="mt-6 pt-6 border-t border-slate-100">
                <h3 className="font-medium text-slate-700 mb-2">{t('events.focusArea')}</h3>
                <span className={`px-3 py-1.5 text-sm metric-${event.metric_focus} rounded capitalize`}>
                  {event.metric_focus}
                </span>
              </div>
            </div>

            {/* Event Images Gallery */}
            {(getAllImages().length > 0 || isOrganizer) && (
              <div className="gcn-card p-6">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                    <ImageIcon size={18} />
                    {t('events.images')}
                  </h2>
                  {isOrganizer && (
                    <div className="flex gap-2">
                      <label className="cursor-pointer">
                        <input
                          type="file"
                          accept="image/*"
                          onChange={(e) => handleFileSelect(e, 'cover')}
                          className="hidden"
                          data-testid="event-cover-upload-input"
                        />
                        <Button 
                          variant="outline" 
                          size="sm" 
                          className="cursor-pointer"
                          disabled={uploading}
                          asChild
                        >
                          <span>
                            <Upload size={16} className="mr-2" />
                            {t('events.setCover')}
                          </span>
                        </Button>
                      </label>
                      <label className="cursor-pointer">
                        <input
                          type="file"
                          accept="image/*"
                          onChange={(e) => handleFileSelect(e, 'gallery')}
                          className="hidden"
                          data-testid="event-gallery-upload-input"
                        />
                        <Button 
                          variant="outline" 
                          size="sm" 
                          className="cursor-pointer"
                          disabled={uploading}
                          asChild
                        >
                          <span>
                            {uploading ? (
                              <>
                                <div className="w-4 h-4 border-2 border-slate-300 border-t-slate-600 rounded-full animate-spin mr-2" />
                                {t('common.uploading')}
                              </>
                            ) : (
                              <>
                                <Plus size={16} className="mr-2" />
                                {t('events.addToGallery')}
                              </>
                            )}
                          </span>
                        </Button>
                      </label>
                    </div>
                  )}
                </div>
                
                {getAllImages().length > 0 ? (
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    {getAllImages().map((imageUrl, index) => (
                      <div 
                        key={index}
                        className="relative group aspect-video rounded-lg overflow-hidden bg-slate-100 cursor-pointer"
                        onClick={() => openLightbox(index)}
                        data-testid={`event-image-${index}`}
                      >
                        <img
                          src={imageUrl}
                          alt={`Event image ${index + 1}`}
                          className="w-full h-full object-cover transition-transform group-hover:scale-105"
                        />
                        {index === 0 && event.cover_image && (
                          <Badge className="absolute top-2 left-2 bg-amber-500 text-white text-xs">
                            {t('events.cover')}
                          </Badge>
                        )}
                        <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-colors flex items-center justify-center">
                          <Eye size={24} className="text-white opacity-0 group-hover:opacity-100 transition-opacity" />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : isOrganizer ? (
                  <div className="text-center py-8 bg-slate-50 rounded-lg border-2 border-dashed border-slate-200">
                    <ImageIcon size={32} className="mx-auto text-slate-300 mb-2" />
                    <p className="text-sm text-slate-500">{t('events.noImages')}</p>
                  </div>
                ) : null}
              </div>
            )}

            {/* Organizer */}
            <div className="gcn-card p-6">
              <h2 className="font-semibold text-slate-900 mb-4">{t('events.organizedBy')}</h2>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <UserAvatar 
                    user={{ full_name: event.organizer_name }}
                    showSectorRing
                  />
                  <div>
                    <p className="font-medium text-slate-900">{event.organizer_name}</p>
                    <p className="text-sm text-slate-500">{t('events.eventOrganizer')}</p>
                  </div>
                </div>
                
                {/* Manage Attendees Button - Only for organizer */}
                {isOrganizer && (
                  <Button
                    onClick={() => navigate(`/events/${eventId}/attendees`)}
                    className="bg-[var(--gcn-brand-primary)] hover:bg-[var(--gcn-brand-primary)]/90"
                    data-testid="manage-attendees-btn"
                  >
                    <Users size={18} className="mr-2" />
                    {t('events.manageAttendees')}
                  </Button>
                )}
              </div>
            </div>
            {/* Schedule Section */}
            <div className="gcn-card p-6">
              <h2 className="font-semibold text-slate-900 mb-4">Event Schedule</h2>
              {scheduleLoading ? (
                <div className="animate-pulse space-y-3">
                  <div className="h-20 bg-slate-200 rounded" />
                  <div className="h-20 bg-slate-200 rounded" />
                </div>
              ) : (
                <>
                  {isOrganizer ? (
                    <EventScheduleManager
                      event={{ ...event, is_organizer: true, userId: user?.id }}
                      schedule={schedule}
                      onScheduleUpdate={fetchSchedule}
                    />
                  ) : (
                    <EventScheduleViewer
                      event={event}
                      schedule={schedule}
                      onSessionClick={(session) => {
                        console.log("Session clicked:", session);
                      }}
                    />
                  )}
                </>
              )}
            </div>
          </div>

          {/* Sidebar - Tickets */}
          <div className="space-y-6">
            {/* My Ticket - Show if user has a ticket */}
            {myTicket && (
              <div className="gcn-card p-6 border-2 border-green-200 bg-green-50/50">
                <div className="flex items-center gap-2 mb-3">
                  <CheckCircle size={24} weight="fill" className="text-green-600" />
                  <h3 className="font-semibold text-green-800">{t('events.youAreRegistered')}</h3>
                </div>
                <div className="p-3 bg-white rounded-lg border border-green-100">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-slate-900">{myTicket.tier_name}</p>
                      <p className="text-xs text-slate-500 capitalize">{myTicket.access_level} Access</p>
                    </div>
                    <Badge className="bg-green-100 text-green-700 border-green-200">
                      {myTicket.purchase_price === 0 ? 'Free' : formatCurrency(myTicket.purchase_price)}
                    </Badge>
                  </div>
                </div>
                
                {/* QR Code Ticket */}
                <TicketQRCode 
                  ticketId={myTicket.id}
                  eventId={eventId}
                  eventTitle={event.title}
                  tierName={myTicket.tier_name}
                  holderName={user?.full_name}
                  eventDate={event.starts_at}
                />
                
                <p className="text-xs text-green-700 mt-3 flex items-center gap-1">
                  <ShieldCheck size={14} />
                  Ticket ID: {myTicket.id.slice(0, 8)}...
                </p>
                
                {/* Add to Calendar Button */}
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button className="w-full mt-4 bg-green-600 hover:bg-green-700 text-white" data-testid="add-to-calendar-btn">
                      <CalendarPlus size={18} className="mr-2" />
                      Add to Calendar
                      <CaretDown size={14} className="ml-2" />
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="center" className="w-56">
                    <DropdownMenuItem 
                      onClick={() => window.open(generateGoogleCalendarUrl(event), '_blank')}
                      className="cursor-pointer"
                      data-testid="calendar-google"
                    >
                      <GoogleLogo size={18} className="mr-2 text-red-500" />
                      Google Calendar
                    </DropdownMenuItem>
                    <DropdownMenuItem 
                      onClick={() => window.open(generateOutlookCalendarUrl(event), '_blank')}
                      className="cursor-pointer"
                      data-testid="calendar-outlook"
                    >
                      <MicrosoftOutlookLogo size={18} className="mr-2 text-blue-600" />
                      Outlook / Office 365
                    </DropdownMenuItem>
                    <DropdownMenuItem 
                      onClick={() => downloadICSFile(event)}
                      className="cursor-pointer"
                      data-testid="calendar-ics"
                    >
                      <DownloadSimple size={18} className="mr-2 text-slate-600" />
                      Download .ics File
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
            )}

            {/* Availability */}
            <div className="gcn-card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-slate-900">{t('events.availability')}</h3>
                {isUpcoming ? (
                  <Badge className="bg-green-100 text-green-700">{t('events.open')}</Badge>
                ) : (
                  <Badge className="bg-slate-100 text-slate-600">{t('events.ended')}</Badge>
                )}
              </div>
              
              <div className="flex items-center gap-2 text-slate-600">
                <Users size={18} className="text-slate-400" />
                <span className="font-mono">
                  {event.attendees_count || 0} / {event.max_attendees}
                </span>
                <span className="text-sm text-slate-500">attendees</span>
              </div>
              
              {spotsLeft <= 10 && spotsLeft > 0 && (
                <p className="mt-2 text-sm text-amber-600 font-medium">
                  Only {spotsLeft} spots left!
                </p>
              )}
              
              {/* Share to Feed Button */}
              <Button
                variant="outline"
                className="w-full mt-4 text-amber-600 hover:bg-amber-50 hover:border-amber-300"
                onClick={() => setShareDialogOpen(true)}
                data-testid="share-event-btn"
              >
                <ShareNetwork size={18} className="mr-2" />
                {t('shareButton.shareToFeed')}
              </Button>
            </div>

            {/* Share to Feed Dialog */}
            <ShareEventToFeedDialog
              open={shareDialogOpen}
              onClose={() => setShareDialogOpen(false)}
              eventId={eventId}
              event={event}
            />

            {/* Ticket Tiers - Only show if user doesn't have a ticket */}
            {isUpcoming && event.ticket_tiers?.length > 0 && !myTicket && (
              <div className="gcn-card p-6">
                <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                  <Ticket size={20} />
                  Ticket Options
                </h3>
                
                <div className="space-y-4">
                  {event.ticket_tiers.map((tier) => {
                    const isSoldOut = tier.quantity_sold >= tier.quantity_available;
                    const isRestricted = tier.sector_restrictions?.length > 0 && 
                      !tier.sector_restrictions.includes(user?.sector);
                    
                    return (
                      <div 
                        key={tier.id}
                        className={`p-4 border rounded-lg transition-all ${
                          isSoldOut || isRestricted
                            ? 'border-slate-200 bg-slate-50 opacity-60'
                            : 'border-slate-200 hover:border-[var(--gcn-gold-accent)]'
                        }`}
                      >
                        <div className="flex justify-between items-start mb-2">
                          <div>
                            <h4 className="font-medium text-slate-900">{tier.name}</h4>
                            <p className="text-xs text-slate-500 mt-0.5">{tier.description}</p>
                          </div>
                          <span className="font-mono font-bold text-lg text-slate-900">
                            {tier.price === 0 ? 'Free' : formatCurrency(tier.price)}
                          </span>
                        </div>
                        
                        {tier.sector_restrictions?.length > 0 && (
                          <div className="flex flex-wrap gap-1 mb-3">
                            {tier.sector_restrictions.map(s => (
                              <SectorBadge key={s} sector={s} size="small" />
                            ))}
                          </div>
                        )}
                        
                        <div className="flex items-center justify-between">
                          <span className="text-xs text-slate-400">
                            {tier.quantity_available - tier.quantity_sold} remaining
                          </span>
                          
                          <Button
                            size="sm"
                            className={isSoldOut || isRestricted ? '' : 'btn-primary'}
                            disabled={isSoldOut || isRestricted || purchasing}
                            onClick={() => handlePurchaseTicket(tier)}
                            data-testid={`buy-ticket-${tier.id}`}
                          >
                            {purchasing && selectedTier === tier.id ? (
                              'Processing...'
                            ) : isSoldOut ? (
                              t('events.soldOut')
                            ) : isRestricted ? (
                              t('events.notEligible')
                            ) : (
                              <>
                                {t('events.getTicket')}
                                <Ticket size={14} className="ml-1" />
                              </>
                            )}
                          </Button>
                        </div>
                      </div>
                    );
                  })}
                </div>
                
                <div className="mt-4 pt-4 border-t border-slate-100 flex items-center gap-2 text-xs text-slate-500">
                  <ShieldCheck size={14} />
                  <span>{t('events.secureCheckout')}</span>
                </div>
                
                {/* Waitlist for sold out events - only show if not registered and not on waitlist yet */}
                {(event.attendees_count >= event.max_attendees) && !myTicket && !waitlistStatus && (
                  <div className="mt-4 p-4 bg-amber-50 border border-amber-200 rounded-lg">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Ticket size={18} className="text-amber-600" />
                        <div>
                          <p className="font-medium text-amber-900">{t('events.eventFull')}</p>
                          <p className="text-xs text-amber-700">{t('events.joinWaitlistDescription')}</p>
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant="outline"
                        className="border-amber-300 text-amber-700 hover:bg-amber-100"
                        onClick={handleJoinWaitlist}
                        disabled={joiningWaitlist}
                        data-testid="join-waitlist-btn"
                      >
                        {joiningWaitlist ? t('events.processing') : t('events.joinWaitlist')}
                      </Button>
                    </div>
                  </div>
                )}
                
                {/* Show waitlist status */}
                {waitlistStatus && waitlistStatus.is_on_waitlist && (
                  <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Ticket size={18} className="text-green-600" />
                        <div>
                          <p className="font-medium text-green-900">{t('events.youAreOnWaitlist')}</p>
                          <p className="text-xs text-green-700">
                            Position: #{waitlistStatus.position} • {waitlistStatus.total_waitlist} total
                          </p>
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant="ghost"
                        className="text-red-600 hover:bg-red-50"
                        onClick={handleLeaveWaitlist}
                        data-testid="leave-waitlist-btn"
                      >
                        Leave
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* No tickets yet - Show add tier button for organizer */}
            {isUpcoming && (!event.ticket_tiers || event.ticket_tiers.length === 0) && (
              <div className="gcn-card p-6 text-center">
                <Ticket size={32} className="mx-auto text-slate-300" />
                {isOrganizer ? (
                  <>
                    <p className="mt-2 text-sm text-slate-600">{t('events.noTicketTiers')}</p>
                    <CreateTicketTierDialog eventId={eventId} onSuccess={fetchEvent} />
                  </>
                ) : (
                  <p className="mt-2 text-sm text-slate-500">
                    Tickets coming soon
                  </p>
                )}
              </div>
            )}
            
            {/* Organizer: Add More Tiers */}
            {isOrganizer && isUpcoming && event.ticket_tiers?.length > 0 && (
              <CreateTicketTierDialog eventId={eventId} onSuccess={fetchEvent} />
            )}
          </div>
        </div>
        
        {/* Image Cropper Modal */}
        {showCropper && selectedFile && (
          <ImageCropper
            file={selectedFile}
            aspectRatio={uploadType === 'cover' ? 16/9 : null}
            onCrop={handleCroppedImage}
            onCancel={() => {
              setShowCropper(false);
              setSelectedFile(null);
            }}
          />
        )}
        
        {/* Image Lightbox */}
        {lightboxOpen && getAllImages().length > 0 && (
          <ImageLightbox
            images={getAllImages()}
            initialIndex={lightboxIndex}
            onClose={() => setLightboxOpen(false)}
          />
        )}
      </main>
    </div>
  );
};

export default EventDetailPage;

const CreateTicketTierDialog = ({ eventId, onSuccess }) => {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    price: 0,
    quantity_available: 100,
    trust_score_required: 0
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name) {
      toast.error(t('toast.enterTierName'));
      return;
    }

    setLoading(true);
    try {
      await ticketsAPI.createTier({
        event_id: eventId,
        ...formData,
        price: parseFloat(formData.price) || 0,
        quantity_available: parseInt(formData.quantity_available) || 100,
        trust_score_required: parseInt(formData.trust_score_required) || 0
      });
      toast.success(t('toast.tierCreated'));
      setOpen(false);
      setFormData({ name: '', description: '', price: 0, quantity_available: 100, trust_score_required: 0 });
      onSuccess();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_create_ticket_tier'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className="w-full mt-4" variant="outline" data-testid="add-ticket-tier-btn">
          <Plus size={16} className="mr-2" />
          Add Ticket Tier
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('events.createTicketTier')}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 mt-4">
          <div>
            <Label htmlFor="tier-name">{t('events.tierName')} *</Label>
            <Input
              id="tier-name"
              placeholder={t('events.ticketTypePlaceholder')}
              className="mt-1.5"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
              data-testid="tier-name-input"
            />
          </div>
          <div>
            <Label htmlFor="tier-desc">{t('events.ticketDescription')}</Label>
            <Input
              id="tier-desc"
              placeholder={t('events.whatsIncluded')}
              className="mt-1.5"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="tier-price">{t('events.tierPrice')}</Label>
              <Input
                id="tier-price"
                type="number"
                min="0"
                step="0.01"
                className="mt-1.5"
                value={formData.price}
                onChange={(e) => setFormData({ ...formData, price: e.target.value })}
                data-testid="tier-price-input"
              />
            </div>
            <div>
              <Label htmlFor="tier-qty">{t('events.tierQty')}</Label>
              <Input
                id="tier-qty"
                type="number"
                min="1"
                className="mt-1.5"
                value={formData.quantity_available}
                onChange={(e) => setFormData({ ...formData, quantity_available: e.target.value })}
              />
            </div>
          </div>
          <div>
            <Label htmlFor="tier-trust">{t('events.tierTrustScore')}</Label>
            <Input
              id="tier-trust"
              type="number"
              min="0"
              max="100"
              className="mt-1.5"
              value={formData.trust_score_required}
              onChange={(e) => setFormData({ ...formData, trust_score_required: e.target.value })}
            />
          </div>
          <Button type="submit" className="w-full btn-primary" disabled={loading} data-testid="create-tier-submit">
            <Plus size={18} className="mr-2" />
            {loading ? 'Creating...' : 'Create Tier'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};


// Share Event to Feed Dialog Component
const ShareEventToFeedDialog = ({ open, onClose, eventId, event }) => {
  const { t } = useTranslation();
  const [visibility, setVisibility] = useState('public');
  const [comment, setComment] = useState('');
  const [loading, setLoading] = useState(false);

  const handleShare = async () => {
    setLoading(true);
    try {
      await eventsAPI.shareToFeed(eventId, {
        visibility,
        comment: comment.trim() || null
      });
      toast.success(t('toast.eventShared'));
      setComment('');
      setVisibility('public');
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_share_event'));
    } finally {
      setLoading(false);
    }
  };

  if (!event) return null;

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ShareNetwork size={20} className="text-amber-600" />
            {t('events.shareEventToFeed')}
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-4 mt-4">
          {/* Event Preview */}
          <div className="p-4 bg-gradient-to-r from-slate-50 to-blue-50/30 dark:from-slate-800/50 dark:to-blue-900/20 rounded-lg border border-slate-200 dark:border-slate-700">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-blue-100">
                <Calendar size={20} className="text-blue-600" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-slate-900 dark:text-slate-100 line-clamp-2">{event.title}</p>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 flex items-center gap-2">
                  <Clock size={14} />
                  {formatDate(event.starts_at)}
                </p>
                <p className="text-sm text-slate-500 dark:text-slate-400 flex items-center gap-2">
                  {event.format === 'virtual' ? <Video size={14} /> : <MapPin size={14} />}
                  {event.location_name || 'Virtual Event'}
                </p>
              </div>
            </div>
            <p className="text-xs text-slate-400 mt-3">{t('events.willBeSharedToFeed')}</p>
          </div>
          
          {/* Visibility Options */}
          <div className="space-y-2">
            <Label className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('events.whoCanSee')}</Label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setVisibility('public')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  visibility === 'public'
                    ? 'border-amber-500 bg-amber-50 dark:bg-amber-900/20'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
                data-testid="event-visibility-public"
              >
                <Globe size={24} className={visibility === 'public' ? 'text-amber-600' : 'text-slate-400'} />
                <span className={`text-sm font-medium ${visibility === 'public' ? 'text-amber-700 dark:text-amber-400' : 'text-slate-600 dark:text-slate-400'}`}>
                  Public
                </span>
                <span className="text-xs text-slate-500 text-center">{t('events.anyoneCanSee')}</span>
              </button>
              <button
                type="button"
                onClick={() => setVisibility('connections')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  visibility === 'connections'
                    ? 'border-amber-500 bg-amber-50 dark:bg-amber-900/20'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
                data-testid="event-visibility-connections"
              >
                <UsersThree size={24} className={visibility === 'connections' ? 'text-amber-600' : 'text-slate-400'} />
                <span className={`text-sm font-medium ${visibility === 'connections' ? 'text-amber-700 dark:text-amber-400' : 'text-slate-600 dark:text-slate-400'}`}>
                  Connections
                </span>
                <span className="text-xs text-slate-500 dark:text-slate-400 text-center">{t('events.onlyConnections')}</span>
              </button>
            </div>
          </div>
          
          {/* Optional Comment */}
          <div>
            <Label className="text-sm font-medium text-slate-700 dark:text-slate-300">{t('events.addComment')}</Label>
            <textarea
              placeholder={t('events.shareThoughts')}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              className="mt-1.5 w-full px-3 py-2 border border-slate-200 dark:border-slate-700 rounded-lg text-sm resize-none focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500 bg-white dark:bg-slate-800"
              rows={3}
            />
          </div>
          
          {/* Actions */}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={onClose}>
              <X size={18} className="mr-2" />
              Cancel
            </Button>
            <Button 
              className="btn-gold"
              onClick={handleShare}
              disabled={loading}
              data-testid="confirm-event-share-btn"
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Sharing...
                </span>
              ) : (
                <>
                  <ShareNetwork size={16} className="mr-1.5" />
                  Share
                </>
              )}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};
