import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { ticketsAPI } from '../../lib/api';
import { ticketCache } from '../../lib/ticketCache';
import { 
  QrCode, 
  DownloadSimple, 
  ShareNetwork, 
  Check, 
  CloudArrowDown, 
  WifiSlash,
  CheckCircle,
  CloudCheck
} from '@phosphor-icons/react';
import { Button } from '../ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { toast } from 'sonner';

export const TicketQRCode = ({ ticketId, eventId, eventTitle, tierName, holderName, eventDate }) => {
  const { t } = useTranslation();
  const [qrData, setQrData] = useState(null);
  const [qrImageDataUrl, setQrImageDataUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showFullScreen, setShowFullScreen] = useState(false);
  const [isOffline, setIsOffline] = useState(!navigator.onLine);
  const [isCached, setIsCached] = useState(false);
  const [isCaching, setIsCaching] = useState(false);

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

  // Check cache status on mount
  useEffect(() => {
    checkCacheStatus();
  }, [ticketId]);

  const checkCacheStatus = async () => {
    try {
      const cached = await ticketCache.isTicketCached(ticketId);
      setIsCached(cached);
    } catch (error) {
      console.error('Failed to check cache status:', error);
    }
  };

  // Load ticket data (from cache or API)
  useEffect(() => {
    loadTicketData();
  }, [ticketId, isOffline]);

  const loadTicketData = async () => {
    setLoading(true);
    
    try {
      // Try to load from cache first if offline
      if (isOffline) {
        const cachedTicket = await ticketCache.getCachedTicket(ticketId);
        if (cachedTicket) {
          setQrData({
            qr_data: cachedTicket.qrData,
            ticket_id: cachedTicket.ticketId,
            event_id: cachedTicket.eventId,
            event_title: cachedTicket.eventTitle,
            tier_name: cachedTicket.tierName,
            holder_name: cachedTicket.holderName,
            status: cachedTicket.status,
            checked_in: cachedTicket.checkedIn
          });
          setQrImageDataUrl(cachedTicket.qrImageDataUrl);
          setIsCached(true);
          setLoading(false);
          return;
        }
      }

      // Fetch from API if online
      const response = await ticketsAPI.getQRData(ticketId);
      setQrData(response.data);
      
      // Check if already cached
      await checkCacheStatus();
      
    } catch (error) {
      console.error('Failed to fetch QR data:', error);
      
      // Try cache as fallback
      try {
        const cachedTicket = await ticketCache.getCachedTicket(ticketId);
        if (cachedTicket) {
          setQrData({
            qr_data: cachedTicket.qrData,
            ticket_id: cachedTicket.ticketId,
            event_id: cachedTicket.eventId,
            event_title: cachedTicket.eventTitle,
            tier_name: cachedTicket.tierName,
            holder_name: cachedTicket.holderName,
            status: cachedTicket.status,
            checked_in: cachedTicket.checkedIn
          });
          setQrImageDataUrl(cachedTicket.qrImageDataUrl);
          setIsCached(true);
          toast.info('Showing cached ticket (offline mode)');
        }
      } catch (cacheError) {
        console.error('Cache fallback failed:', cacheError);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSaveOffline = async () => {
    if (!qrData) return;
    
    setIsCaching(true);
    try {
      // Token is in httpOnly cookie, not accessible to JS
// QR code generation uses backend API with cookies
      
      // Fetch and encode the QR image
      const imageDataUrl = await ticketCache.fetchAndEncodeQRImage(
        ticketsAPI.getQRCodeImage(ticketId),
        token
      );
      
      // Cache the ticket
      await ticketCache.cacheTicket({
        ticketId: ticketId,
        eventId: eventId || qrData.event_id,
        eventTitle: eventTitle || qrData.event_title,
        tierName: tierName || qrData.tier_name,
        holderName: holderName || qrData.holder_name,
        qrData: qrData.qr_data,
        qrImageDataUrl: imageDataUrl,
        status: qrData.status,
        checkedIn: qrData.checked_in,
        eventDate: eventDate
      });
      
      setIsCached(true);
      setQrImageDataUrl(imageDataUrl);
      toast.success(t('toast.ticket_saved_for_offline_access'));
    } catch (error) {
      console.error('Failed to cache ticket:', error);
      toast.error(t('toast.failed_to_save_ticket_offline'));
    } finally {
      setIsCaching(false);
    }
  };

  const handleRemoveFromCache = async () => {
    try {
      await ticketCache.removeTicket(ticketId);
      setIsCached(false);
      setQrImageDataUrl(null);
      toast.success(t('toast.removed_from_offline_storage'));
    } catch (error) {
      toast.error(t('toast.failed_to_remove_from_cache'));
    }
  };

  const handleDownload = async () => {
    try {
      // Use cached image if available
      if (qrImageDataUrl) {
        const link = document.createElement('a');
        link.href = qrImageDataUrl;
        link.download = `GCN_Ticket_${ticketId.slice(0, 8)}.png`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        toast.success(t('toast.qr_code_downloaded'));
        return;
      }
      
      // Token is in httpOnly cookie, not accessible to JS
// QR code generation uses backend API with cookies
      const response = await fetch(ticketsAPI.getQRCodeImage(ticketId), {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `GCN_Ticket_${ticketId.slice(0, 8)}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      toast.success(t('toast.qr_code_downloaded'));
    } catch (error) {
      toast.error(t('toast.failed_to_download_qr_code'));
    }
  };

  const handleShare = async () => {
    if (navigator.share) {
      try {
        let blob;
        
        // Use cached image if available
        if (qrImageDataUrl) {
          const response = await fetch(qrImageDataUrl);
          blob = await response.blob();
        } else {
          // Token is in httpOnly cookie, not accessible to JS
// QR code generation uses backend API with cookies
          const response = await fetch(ticketsAPI.getQRCodeImage(ticketId), {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          blob = await response.blob();
        }
        
        const file = new File([blob], 'ticket.png', { type: 'image/png' });
        
        await navigator.share({
          title: `GCN Ticket - ${eventTitle}`,
          text: `My ticket for ${eventTitle}`,
          files: [file]
        });
      } catch (error) {
        if (error.name !== 'AbortError') {
          toast.error(t('toast.failed_to_share_ticket'));
        }
      }
    } else {
      navigator.clipboard.writeText(qrData?.qr_data || '');
      toast.success(t('toast.ticket_data_copied_to_clipboard'));
    }
  };

  if (loading) {
    return (
      <div className="p-4 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-[var(--gcn-brand-primary)]" />
      </div>
    );
  }

  if (!qrData) {
    return null;
  }

  const QRCodeImage = ({ size = 'normal' }) => {
    // Use cached data URL if available, otherwise fetch from server
    const imageSrc = qrImageDataUrl || (() => {
      // Token is in httpOnly cookie, not accessible to JS
// QR code generation uses backend API with cookies
      return `${ticketsAPI.getQRCodeImage(ticketId)}?token=${token}`;
    })();
    
    return (
      <div className={`bg-white p-4 rounded-xl relative ${size === 'large' ? '' : ''}`}>
        <img 
          src={imageSrc}
          alt={t('tickets.ticketQrAlt')}
          className={size === 'large' ? 'w-64 h-64' : 'w-32 h-32'}
          onError={(e) => {
            e.target.style.display = 'none';
            if (e.target.nextSibling) {
              e.target.nextSibling.style.display = 'flex';
            }
          }}
        />
        <div className="hidden items-center justify-center w-32 h-32 bg-slate-100 rounded text-slate-400">
          <QrCode size={48} />
        </div>
      </div>
    );
  };

  return (
    <div className="mt-4">
      {/* Offline indicator */}
      {isOffline && (
        <div className="mb-2 flex items-center gap-2 text-amber-600 text-xs bg-amber-50 px-3 py-1.5 rounded-full w-fit">
          <WifiSlash size={14} weight="bold" />
          Offline Mode {isCached && '- Using cached ticket'}
        </div>
      )}
      
      {/* Compact QR display */}
      <div className="flex items-center gap-4 p-3 bg-white rounded-lg border border-green-100">
        <Dialog open={showFullScreen} onOpenChange={setShowFullScreen}>
          <DialogTrigger asChild>
            <button className="flex-shrink-0 hover:opacity-80 transition-opacity cursor-pointer relative" data-testid="qr-code-preview">
              <QRCodeImage size="normal" />
              {isCached && (
                <div className="absolute -top-1 -right-1 bg-green-500 rounded-full p-0.5">
                  <CloudCheck size={12} weight="bold" className="text-white" />
                </div>
              )}
            </button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-md" aria-describedby="ticket-dialog-description">
            <DialogHeader>
              <DialogTitle className="text-center">Your Event Ticket</DialogTitle>
            </DialogHeader>
            <p id="ticket-dialog-description" className="sr-only">
              Your QR code ticket for event check-in
            </p>
            <div className="flex flex-col items-center py-6">
              <div className="relative">
                <QRCodeImage size="large" />
                {isCached && (
                  <div className="absolute -top-2 -right-2 bg-green-500 rounded-full p-1">
                    <CloudCheck size={16} weight="bold" className="text-white" />
                  </div>
                )}
              </div>
              <div className="mt-4 text-center">
                <h3 className="font-semibold text-slate-900">{eventTitle}</h3>
                <p className="text-sm text-slate-600">{tierName}</p>
                <p className="text-xs text-slate-500 mt-1">{holderName}</p>
              </div>
              
              {/* Offline status in dialog */}
              {isCached && (
                <div className="mt-3 flex items-center gap-2 text-green-600 text-xs bg-green-50 px-3 py-1.5 rounded-full">
                  <CloudCheck size={14} weight="bold" />
                  Available Offline
                </div>
              )}
              
              <div className="flex flex-wrap gap-3 mt-6 justify-center">
                <Button variant="outline" onClick={handleDownload} className="flex items-center gap-2">
                  <DownloadSimple size={18} />
                  Download
                </Button>
                <Button variant="outline" onClick={handleShare} className="flex items-center gap-2">
                  <ShareNetwork size={18} />
                  {t('common.share')}
                </Button>
                
                {/* Save for offline / Remove from cache */}
                {!isCached ? (
                  <Button 
                    variant="outline" 
                    onClick={handleSaveOffline}
                    disabled={isCaching || isOffline}
                    className="flex items-center gap-2 border-green-200 text-green-700 hover:bg-green-50"
                    data-testid="save-offline-btn"
                  >
                    {isCaching ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-green-600" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <CloudArrowDown size={18} />
                        Save Offline
                      </>
                    )}
                  </Button>
                ) : (
                  <Button 
                    variant="ghost" 
                    onClick={handleRemoveFromCache}
                    className="flex items-center gap-2 text-slate-500 hover:text-red-600"
                    data-testid="remove-offline-btn"
                  >
                    Remove from Cache
                  </Button>
                )}
              </div>
              
              <p className="text-xs text-slate-400 mt-4 text-center">
                Show this QR code at the event entrance for check-in
              </p>
            </div>
          </DialogContent>
        </Dialog>
        
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-slate-900 flex items-center gap-2">
            <QrCode size={16} className="text-green-600" />
            Mobile Ticket
            {isCached && (
              <span className="text-xs text-green-600 flex items-center gap-1">
                <CloudCheck size={12} weight="bold" />
                Offline
              </span>
            )}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            Tap to view full QR code
          </p>
        </div>
        
        <div className="flex gap-2">
          {!isCached && !isOffline && (
            <Button 
              variant="ghost" 
              size="sm" 
              onClick={handleSaveOffline}
              disabled={isCaching}
              className="p-2 text-green-600 hover:text-green-700 hover:bg-green-50"
              title={t('tickets.saveOffline')}
              data-testid="save-offline-compact-btn"
            >
              <CloudArrowDown size={18} />
            </Button>
          )}
          <Button 
            variant="ghost" 
            size="sm" 
            onClick={handleDownload}
            className="p-2"
            title={t('tickets.downloadQR')}
          >
            <DownloadSimple size={18} />
          </Button>
        </div>
      </div>
      
      {qrData.checked_in && (
        <div className="mt-2 flex items-center gap-2 text-green-600 text-sm">
          <Check size={16} weight="bold" />
          Already checked in
        </div>
      )}
    </div>
  );
};

export default TicketQRCode;
