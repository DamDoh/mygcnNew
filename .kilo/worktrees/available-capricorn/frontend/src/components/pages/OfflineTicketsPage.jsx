import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { ticketCache } from '../../lib/ticketCache';
import { Navigation } from '../common/Navigation';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import { toast } from 'sonner';
import {
  ArrowLeft,
  CloudCheck,
  Trash,
  QrCode,
  Calendar,
  WifiSlash,
  Ticket,
  Database,
  DownloadSimple,
  ShareNetwork
} from '@phosphor-icons/react';

const OfflineTicketsPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(!navigator.onLine);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [showQRDialog, setShowQRDialog] = useState(false);

  // Monitor online/offline status
  useEffect(() => {
    const handleOnline = () => setIsOffline(false);
    const handleOffline = () => setIsOffline(true);
    
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  useEffect(() => {
    loadCachedTickets();
  }, []);

  const loadCachedTickets = async () => {
    try {
      const cachedTickets = await ticketCache.getAllCachedTickets();
      setTickets(cachedTickets);
    } catch (error) {
      console.error('Failed to load cached tickets:', error);
      toast.error(t(t('toast.errors_generic'), 'Failed to load offline tickets'));
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveTicket = async (ticketId) => {
    try {
      await ticketCache.removeTicket(ticketId);
      setTickets(tickets.filter(t => t.ticketId !== ticketId));
      toast.success(t('tickets.ticketRemoved'));
    } catch (error) {
      toast.error(t(t('toast.errors_generic'), 'Failed to remove ticket'));
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm(t('tickets.confirmRemoveAll'))) {
      return;
    }

    try {
      await ticketCache.clearAllTickets();
      setTickets([]);
      toast.success(t('tickets.allTicketsCleared'));
    } catch (error) {
      toast.error(t(t('toast.errors_generic'), 'Failed to clear tickets'));
    }
  };

  const handleViewTicket = (ticket) => {
    setSelectedTicket(ticket);
    setShowQRDialog(true);
  };

  const handleDownload = (ticket) => {
    if (!ticket.qrImageDataUrl) {
      toast.error(t('tickets.qrNotAvailable'));
      return;
    }

    const link = document.createElement('a');
    link.href = ticket.qrImageDataUrl;
    link.download = `GCN_Ticket_${ticket.ticketId.slice(0, 8)}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    toast.success(t('tickets.qrDownloaded'));
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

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
      
      <main className="max-w-4xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-4"
          >
            <ArrowLeft size={20} />
            <span>{t('common.back')}</span>
          </button>
          
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-serif font-bold text-slate-900 flex items-center gap-3">
                <CloudCheck size={28} className="text-green-600" />
                {t('tickets.offlineTickets')}
              </h1>
              <p className="text-slate-600 mt-1">
                {t('tickets.offlineTicketsDescription')}
              </p>
            </div>
            
            {tickets.length > 0 && (
              <Button
                variant="outline"
                onClick={handleClearAll}
                className="text-red-600 hover:bg-red-50"
              >
                <Trash size={16} className="mr-2" />
                {t('tickets.clearAll')}
              </Button>
            )}
          </div>
        </div>

        {/* Offline indicator */}
        {isOffline && (
          <div className="mb-6 flex items-center gap-2 text-amber-700 bg-amber-50 px-4 py-3 rounded-lg border border-amber-200">
            <WifiSlash size={20} weight="bold" />
            <span className="font-medium">{t('tickets.youAreOffline')}</span>
            <span className="text-amber-600">{t('tickets.cachedTicketsShown')}</span>
          </div>
        )}

        {/* Stats */}
        <div className="gcn-card p-4 mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-100 rounded-lg">
              <Database size={24} className="text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{tickets.length}</p>
              <p className="text-xs text-slate-500">{t('tickets.ticketsCached')}</p>
            </div>
          </div>

          <Badge className="bg-green-100 text-green-700 border-green-200">
            {t('tickets.indexedDbStorage')}
          </Badge>
        </div>

        {/* Tickets List */}
        {tickets.length === 0 ? (
          <div className="gcn-card p-12 text-center">
            <CloudCheck size={48} className="mx-auto text-slate-300 mb-4" />
            <h3 className="font-medium text-slate-900 mb-2">{t('tickets.noOfflineTickets')}</h3>
            <p className="text-sm text-slate-500 mb-6">
              {t('tickets.saveTicketsDescription')}
            </p>
            <Button onClick={() => navigate('/events')} className="bg-[var(--gcn-brand-primary)]">
              <Ticket size={16} className="mr-2" />
              {t('tickets.browseEvents')}
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {tickets.map((ticket) => (
              <div 
                key={ticket.ticketId}
                className="gcn-card p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start gap-4">
                  {/* QR Preview */}
                  <button
                    onClick={() => handleViewTicket(ticket)}
                    className="flex-shrink-0 bg-white p-2 rounded-lg border hover:border-green-300 transition-colors"
                  >
                    {ticket.qrImageDataUrl ? (
                      <img 
                        src={ticket.qrImageDataUrl} 
                        alt={t('offlineTickets.qrCodeAlt')}
                        className="w-20 h-20"
                      />
                    ) : (
                      <div className="w-20 h-20 flex items-center justify-center bg-slate-100 rounded">
                        <QrCode size={32} className="text-slate-400" />
                      </div>
                    )}
                  </button>
                  
                  {/* Ticket Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-slate-900 truncate">
                      {ticket.eventTitle}
                    </h3>
                    <p className="text-sm text-slate-600 mt-0.5">{ticket.tierName}</p>
                    <p className="text-xs text-slate-500 mt-1">{ticket.holderName}</p>
                    
                    <div className="flex items-center gap-4 mt-2 text-xs text-slate-400">
                      <span className="flex items-center gap-1">
                        <Calendar size={12} />
                        {t('tickets.cached')}: {formatDate(ticket.cachedAt)}
                      </span>
                      {ticket.checkedIn && (
                        <Badge className="bg-green-100 text-green-700 text-xs">
                          {t('tickets.checkedIn')}
                        </Badge>
                      )}
                    </div>
                  </div>
                  
                  {/* Actions */}
                  <div className="flex flex-col gap-2">
                    <Button
                      size="sm"
                      onClick={() => handleViewTicket(ticket)}
                      className="bg-[var(--gcn-brand-primary)]"
                    >
                      <QrCode size={14} className="mr-1" />
                      {t('tickets.view')}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRemoveTicket(ticket.ticketId)}
                      className="text-red-600 hover:bg-red-50"
                    >
                      <Trash size={14} className="mr-1" />
                      {t('tickets.remove')}
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* QR Code Dialog */}
      <Dialog open={showQRDialog} onOpenChange={setShowQRDialog}>
        <DialogContent className="sm:max-w-md" aria-describedby="offline-ticket-description">
          <DialogHeader>
            <DialogTitle className="text-center">{t('tickets.offlineTicket')}</DialogTitle>
          </DialogHeader>
          <p id="offline-ticket-description" className="sr-only">
            {t('tickets.offlineTicketDescription')}
          </p>
          
          {selectedTicket && (
            <div className="flex flex-col items-center py-6">
              <div className="relative">
                {selectedTicket.qrImageDataUrl ? (
                  <div className="bg-white p-4 rounded-xl">
                    <img 
                      src={selectedTicket.qrImageDataUrl} 
                      alt={t('offlineTickets.qrCodeAlt')}
                      className="w-64 h-64"
                    />
                  </div>
                ) : (
                  <div className="w-64 h-64 flex items-center justify-center bg-slate-100 rounded-xl">
                    <QrCode size={64} className="text-slate-400" />
                  </div>
                )}
                <div className="absolute -top-2 -right-2 bg-green-500 rounded-full p-1">
                  <CloudCheck size={16} weight="bold" className="text-white" />
                </div>
              </div>
              
              <div className="mt-4 text-center">
                <h3 className="font-semibold text-slate-900">{selectedTicket.eventTitle}</h3>
                <p className="text-sm text-slate-600">{selectedTicket.tierName}</p>
                <p className="text-xs text-slate-500 mt-1">{selectedTicket.holderName}</p>
              </div>
              
              <div className="mt-3 flex items-center gap-2 text-green-600 text-xs bg-green-50 px-3 py-1.5 rounded-full">
                <CloudCheck size={14} weight="bold" />
                {t('tickets.availableOffline')}
              </div>

              <div className="flex gap-3 mt-6">
                <Button
                  variant="outline"
                  onClick={() => handleDownload(selectedTicket)}
                  className="flex items-center gap-2"
                >
                  <DownloadSimple size={18} />
                  {t('tickets.download')}
                </Button>
              </div>

              <p className="text-xs text-slate-400 mt-4 text-center">
                {t('tickets.showQrCode')}
              </p>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default OfflineTicketsPage;
