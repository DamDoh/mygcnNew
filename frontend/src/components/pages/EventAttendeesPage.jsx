import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { eventsAPI } from '../../lib/api';
import { formatDate, formatCurrency, SECTORS } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { QRScanner } from '../common/QRScanner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Badge } from '../ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter,
} from '../ui/dialog';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from '../ui/dropdown-menu';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { Textarea } from '../ui/textarea';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import {
  ArrowLeft,
  Users,
  MagnifyingGlass,
  CheckCircle,
  XCircle,
  DotsThree,
  Export,
  Bell,
  ChartPie,
  Ticket,
  CurrencyDollar,
  UserCheck,
  Clock,
  Funnel,
  QrCode,
  ArrowClockwise,
  Warning,
  Check,
  X
} from '@phosphor-icons/react';

const EventAttendeesPage = () => {
  const { t } = useTranslation();
  const { eventId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [event, setEvent] = useState(null);
  const [attendees, setAttendees] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterTier, setFilterTier] = useState('all');
  const [filterStatus, setFilterStatus] = useState('all');
  const [filterCheckedIn, setFilterCheckedIn] = useState('all');
  const [showNotifyDialog, setShowNotifyDialog] = useState(false);
  const [notifyTitle, setNotifyTitle] = useState('');
  const [notifyMessage, setNotifyMessage] = useState('');
  const [sendingNotification, setSendingNotification] = useState(false);
  const [activeTab, setActiveTab] = useState('attendees'); // 'attendees' or 'analytics'
  const [showQRScanner, setShowQRScanner] = useState(false);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      
      // Build params for filtering
      const params = {};
      if (searchQuery) params.search = searchQuery;
      if (filterTier !== 'all') params.tier_id = filterTier;
      if (filterStatus !== 'all') params.status = filterStatus;
      if (filterCheckedIn !== 'all') params.checked_in = filterCheckedIn === 'checked_in';
      
      const [attendeesRes, statsRes, eventRes] = await Promise.all([
        eventsAPI.getAttendees(eventId, params),
        eventsAPI.getAttendeeStats(eventId),
        eventsAPI.get(eventId)
      ]);
      
      setAttendees(attendeesRes.data.attendees || []);
      setStats(statsRes.data);
      setEvent(eventRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      if (error.response?.status === 403) {
        toast.error(t('toast.you_do_not_have_permission_to_manage_this_event'));
        navigate('/events');
      } else {
        toast.error(t('toast.failed_to_load_attendee_data'));
      }
    } finally {
      setLoading(false);
    }
  }, [eventId, searchQuery, filterTier, filterStatus, filterCheckedIn, navigate]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleCheckIn = async (ticketId) => {
    try {
      await eventsAPI.checkInAttendee(eventId, ticketId);
      toast.success(t('toast.attendee_checked_in'));
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_check_in'));
    }
  };

  const handleUndoCheckIn = async (ticketId) => {
    try {
      await eventsAPI.undoCheckIn(eventId, ticketId);
      toast.success(t('toast.check_in_undone'));
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_undo_check_in'));
    }
  };

  const handleCancelTicket = async (ticketId) => {
    if (!window.confirm('Are you sure you want to cancel this ticket? This action cannot be undone.')) {
      return;
    }
    
    try {
      await eventsAPI.cancelTicket(eventId, ticketId);
      toast.success(t('toast.ticket_cancelled'));
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_cancel_ticket'));
    }
  };

  const handleExport = async () => {
    try {
      const response = await eventsAPI.exportAttendees(eventId);
      const blob = new Blob([response.data], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${event?.title || 'attendees'}_attendees.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      toast.success(t('toast.attendee_list_exported'));
    } catch (error) {
      toast.error(t('toast.failed_to_export_attendees'));
    }
  };

  const handleNotifyAll = async () => {
    if (!notifyTitle || !notifyMessage) {
      toast.error(t('toast.please_enter_both_title_and_message'));
      return;
    }
    
    setSendingNotification(true);
    try {
      const response = await eventsAPI.notifyAttendees(eventId, {
        title: notifyTitle,
        message: notifyMessage
      });
      toast.success(response.data.message);
      setShowNotifyDialog(false);
      setNotifyTitle('');
      setNotifyMessage('');
    } catch (error) {
      toast.error(t('toast.failed_to_send_notification'));
    } finally {
      setSendingNotification(false);
    }
  };

  // Memoize unique tiers for filter dropdown to avoid recalculating on every render
  const uniqueTiers = useMemo(() => {
    const tierIds = [...new Set(attendees.map(a => a.tier_id))];
    return tierIds.map(tierId => {
      const attendee = attendees.find(a => a.tier_id === tierId);
      return { id: tierId, name: attendee?.tier_name || tierId };
    });
  }, [attendees]);

  // Memoize sector distribution calculations for analytics chart
  const sectorDistributionData = useMemo(() => {
    if (!stats?.sector_distribution) return [];
    const total = Object.values(stats.sector_distribution).reduce((a, b) => a + b, 0);
    return Object.entries(stats.sector_distribution).map(([sector, count]) => {
      const percentage = ((count / total) * 100).toFixed(1);
      const sectorInfo = SECTORS[sector] || { name: sector, color: '#64748b' };
      return { sector, count, percentage, sectorInfo };
    });
  }, [stats?.sector_distribution]);

  // Memoize registration timeline data
  const timelineData = useMemo(() => {
    if (!stats?.registration_timeline) return [];
    const entries = Object.entries(stats.registration_timeline)
      .sort(([a], [b]) => a.localeCompare(b))
      .slice(-14);
    const maxCount = Math.max(...Object.values(stats.registration_timeline));
    return entries.map(([date, count]) => ({
      date,
      count,
      height: (count / maxCount) * 100
    }));
  }, [stats?.registration_timeline]);

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Navigation />
        <div className="flex items-center justify-center h-[60vh]">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[var(--gcn-brand-primary)]" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <button
            onClick={() => navigate(`/events/${eventId}`)}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-4"
          >
            <ArrowLeft size={20} />
            <span>{t('events.backToEvent')}</span>
          </button>
          
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-serif font-bold text-slate-900">
                Attendee Management
              </h1>
              <p className="text-slate-600 mt-1">{event?.title}</p>
            </div>
            
            <div className="flex items-center gap-3">
              <Button
                onClick={() => setShowQRScanner(true)}
                className="flex items-center gap-2 bg-green-600 hover:bg-green-700"
                data-testid="scan-qr-btn"
              >
                <QrCode size={18} />
                Scan QR
              </Button>
              
              <Button
                variant="outline"
                onClick={handleExport}
                className="flex items-center gap-2"
                data-testid="export-btn"
              >
                <Export size={18} />
                Export CSV
              </Button>
              
              <Dialog open={showNotifyDialog} onOpenChange={setShowNotifyDialog}>
                <DialogTrigger asChild>
                  <Button className="flex items-center gap-2 bg-[var(--gcn-brand-primary)]" data-testid="notify-btn">
                    <Bell size={18} />
                    {t('events.notifyAll')}
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>{t('events.sendNotification')}</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-4">
                    <div>
                      <label className="text-sm font-medium text-slate-700">Title</label>
                      <Input
                        value={notifyTitle}
                        onChange={(e) => setNotifyTitle(e.target.value)}
                        placeholder={t('events.attendeesSubjectPlaceholder')}
                        className="mt-1"
                        data-testid="notify-title"
                      />
                    </div>
                    <div>
                      <label className="text-sm font-medium text-slate-700">Message</label>
                      <Textarea
                        value={notifyMessage}
                        onChange={(e) => setNotifyMessage(e.target.value)}
                        placeholder={t('events.enterMessage')}
                        rows={4}
                        className="mt-1"
                        data-testid="notify-message"
                      />
                    </div>
                  </div>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setShowNotifyDialog(false)}>
                      <X size={18} className="mr-2" />
                      Cancel
                    </Button>
                    <Button 
                      onClick={handleNotifyAll}
                      disabled={sendingNotification}
                      className="bg-[var(--gcn-brand-primary)]"
                      data-testid="send-notify-btn"
                    >
                      {sendingNotification ? 'Sending...' : `Send to ${stats?.summary?.valid_tickets || 0} Attendees`}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            </div>
          </div>
        </div>

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="gcn-card p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <Users size={24} className="text-blue-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.summary.total_registered}</p>
                  <p className="text-xs text-slate-500">Total Registered</p>
                </div>
              </div>
              <div className="mt-2">
                <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-blue-500 rounded-full transition-all"
                    style={{ width: `${Math.min(stats.summary.capacity_percentage, 100)}%` }}
                  />
                </div>
                <p className="text-xs text-slate-500 mt-1">{stats.summary.capacity_percentage}% of capacity</p>
              </div>
            </div>
            
            <div className="gcn-card p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 rounded-lg">
                  <UserCheck size={24} className="text-green-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.summary.checked_in}</p>
                  <p className="text-xs text-slate-500">{t('events.checkedIn')}</p>
                </div>
              </div>
              <p className="text-xs text-green-600 mt-2 font-medium">
                {stats.summary.check_in_rate}% check-in rate
              </p>
            </div>
            
            <div className="gcn-card p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-amber-100 rounded-lg">
                  <CurrencyDollar size={24} className="text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">${stats.summary.total_revenue.toFixed(0)}</p>
                  <p className="text-xs text-slate-500">Total Revenue</p>
                </div>
              </div>
            </div>
            
            <div className="gcn-card p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-red-100 rounded-lg">
                  <XCircle size={24} className="text-red-500" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.summary.cancelled_tickets}</p>
                  <p className="text-xs text-slate-500">Cancelled</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="flex border-b border-slate-200 mb-6">
          <button
            onClick={() => setActiveTab('attendees')}
            className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'attendees'
                ? 'border-[var(--gcn-brand-primary)] text-[var(--gcn-brand-primary)]'
                : 'border-transparent text-slate-500 hover:text-slate-700'
            }`}
            data-testid="tab-attendees"
          >
            <Users size={18} className="inline mr-2" />
            Attendees ({attendees.length})
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'analytics'
                ? 'border-[var(--gcn-brand-primary)] text-[var(--gcn-brand-primary)]'
                : 'border-transparent text-slate-500 hover:text-slate-700'
            }`}
            data-testid="tab-analytics"
          >
            <ChartPie size={18} className="inline mr-2" />
            Analytics
          </button>
        </div>

        {activeTab === 'attendees' ? (
          <>
            {/* Filters */}
            <div className="gcn-card p-4 mb-6">
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="flex-1 relative">
                  <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                  <Input
                    placeholder={t('events.searchByNameEmail')}
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="pl-10"
                    data-testid="search-input"
                  />
                </div>
                
                <Select value={filterTier} onValueChange={setFilterTier}>
                  <SelectTrigger className="w-[180px]" data-testid="filter-tier">
                    <Ticket size={16} className="mr-2" />
                    <SelectValue placeholder={t('events.allTiers')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('events.allTiers')}</SelectItem>
                    {uniqueTiers.map(tier => (
                      <SelectItem key={tier.id} value={tier.id}>{tier.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                
                <Select value={filterStatus} onValueChange={setFilterStatus}>
                  <SelectTrigger className="w-[150px]" data-testid="filter-status">
                    <SelectValue placeholder={t('events.allStatus')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('events.allStatus')}</SelectItem>
                    <SelectItem value="valid">{t('events.validStatus')}</SelectItem>
                    <SelectItem value="cancelled">{t('events.cancelledStatus')}</SelectItem>
                  </SelectContent>
                </Select>
                
                <Select value={filterCheckedIn} onValueChange={setFilterCheckedIn}>
                  <SelectTrigger className="w-[160px]" data-testid="filter-checkin">
                    <SelectValue placeholder={t('events.allCheckIn')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">{t('events.allCheckIn')}</SelectItem>
                    <SelectItem value="checked_in">{t('events.checkedIn')}</SelectItem>
                    <SelectItem value="not_checked_in">{t('events.notCheckedIn')}</SelectItem>
                  </SelectContent>
                </Select>
                
                <Button variant="ghost" onClick={fetchData} className="px-3">
                  <ArrowClockwise size={18} />
                </Button>
              </div>
            </div>

            {/* Attendees Table */}
            <div className="gcn-card overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-slate-50 border-b border-slate-200">
                    <tr>
                      <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Attendee</th>
                      <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Sector</th>
                      <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Ticket</th>
                      <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Status</th>
                      <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Check-in</th>
                      <th className="text-right px-4 py-3 text-xs font-medium text-slate-500 uppercase tracking-wider">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {attendees.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="px-4 py-12 text-center text-slate-500">
                          No attendees found
                        </td>
                      </tr>
                    ) : (
                      attendees.map((attendee) => (
                        <tr key={attendee.ticket_id} className="hover:bg-slate-50 transition-colors">
                          <td className="px-4 py-4">
                            <div className="flex items-center gap-3">
                              <UserAvatar 
                                user={{ full_name: attendee.user_name, avatar_url: attendee.user_avatar }}
                                size="sm"
                              />
                              <div>
                                <p className="font-medium text-slate-900">{attendee.user_name}</p>
                                <p className="text-xs text-slate-500">{attendee.user_email || t('events.noEmail')}</p>
                              </div>
                            </div>
                          </td>
                          <td className="px-4 py-4">
                            {attendee.user_sector && (
                              <SectorBadge sector={attendee.user_sector} />
                            )}
                          </td>
                          <td className="px-4 py-4">
                            <div>
                              <p className="text-sm font-medium text-slate-900">{attendee.tier_name}</p>
                              <p className="text-xs text-slate-500">
                                {attendee.purchase_price === 0 ? 'Free' : formatCurrency(attendee.purchase_price)}
                              </p>
                            </div>
                          </td>
                          <td className="px-4 py-4">
                            {attendee.status === 'valid' ? (
                              <Badge className="bg-green-100 text-green-700 border-green-200">Valid</Badge>
                            ) : (
                              <Badge className="bg-red-100 text-red-700 border-red-200">Cancelled</Badge>
                            )}
                          </td>
                          <td className="px-4 py-4">
                            {attendee.checked_in ? (
                              <div className="flex items-center gap-2 text-green-600">
                                <CheckCircle size={18} weight="fill" />
                                <span className="text-sm">{t('events.checkedIn')}</span>
                              </div>
                            ) : (
                              <span className="text-sm text-slate-500">Not yet</span>
                            )}
                          </td>
                          <td className="px-4 py-4 text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" size="sm" data-testid={`actions-${attendee.ticket_id}`}>
                                  <DotsThree size={20} weight="bold" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                {attendee.status === 'valid' && !attendee.checked_in && (
                                  <DropdownMenuItem 
                                    onClick={() => handleCheckIn(attendee.ticket_id)}
                                    className="text-green-600"
                                  >
                                    <Check size={16} className="mr-2" />
                                    {t('events.checkIn')}
                                  </DropdownMenuItem>
                                )}
                                {attendee.checked_in && (
                                  <DropdownMenuItem 
                                    onClick={() => handleUndoCheckIn(attendee.ticket_id)}
                                  >
                                    <ArrowClockwise size={16} className="mr-2" />
                                    {t('events.undoCheckIn')}
                                  </DropdownMenuItem>
                                )}
                                <DropdownMenuSeparator />
                                {attendee.status === 'valid' && (
                                  <DropdownMenuItem 
                                    onClick={() => handleCancelTicket(attendee.ticket_id)}
                                    className="text-red-600"
                                  >
                                    <X size={16} className="mr-2" />
                                    {t('events.cancelTicket')}
                                  </DropdownMenuItem>
                                )}
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        ) : (
          /* Analytics Tab */
          <div className="grid md:grid-cols-2 gap-6">
            {/* Tier Breakdown */}
            <div className="gcn-card p-6">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <Ticket size={20} />
                Ticket Tier Breakdown
              </h3>
              <div className="space-y-4">
                {stats && Object.entries(stats.tier_breakdown).map(([tierName, data]) => (
                  <div key={tierName} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium text-slate-900">{tierName}</p>
                      <p className="text-xs text-slate-500">
                        {data.checked_in}/{data.count} checked in
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-mono font-bold text-slate-900">{data.count}</p>
                      <p className="text-xs text-green-600">${data.revenue.toFixed(2)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Sector Distribution */}
            <div className="gcn-card p-6">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <ChartPie size={20} />
                Sector Distribution
              </h3>
              <div className="space-y-3">
                {sectorDistributionData.map(({ sector, count, percentage, sectorInfo }) => (
                  <div key={sector}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-sm font-medium text-slate-700">
                        {t(`sectors.${sector}.name`, { defaultValue: sectorInfo.name })}
                      </span>
                      <span className="text-sm text-slate-500">{count} ({percentage}%)</span>
                    </div>
                    <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div 
                        className="h-full rounded-full transition-all"
                        style={{ 
                          width: `${percentage}%`,
                          backgroundColor: sectorInfo.color 
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Registration Timeline */}
            <div className="gcn-card p-6 md:col-span-2">
              <h3 className="font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <Clock size={20} />
                Registration Timeline
              </h3>
              {timelineData.length > 0 ? (
                <div className="flex items-end gap-1 h-32">
                  {timelineData.map(({ date, count, height }) => (
                    <div 
                      key={date} 
                      className="flex-1 flex flex-col items-center group"
                    >
                      <div 
                        className="w-full bg-[var(--gcn-brand-primary)] rounded-t transition-all hover:bg-[var(--gcn-gold-accent)]"
                        style={{ height: `${Math.max(height, 4)}%` }}
                        title={`${date}: ${count} registrations`}
                      />
                      <span className="text-[10px] text-slate-400 mt-1 rotate-45 origin-left whitespace-nowrap">
                        {date.slice(5)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-500 text-center py-8">No registration data available</p>
              )}
            </div>
          </div>
        )}
      </main>
      
      {/* QR Scanner Dialog */}
      <QRScanner 
        eventId={eventId}
        isOpen={showQRScanner}
        onClose={() => setShowQRScanner(false)}
        onCheckIn={fetchData}
      />
    </div>
  );
};

export default EventAttendeesPage;
