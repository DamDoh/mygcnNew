import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { eventsAPI } from '../../lib/api';
import { SectorBadge } from './SectorBadge';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import { toast } from 'sonner';
import {
  Camera,
  CameraSlash,
  CheckCircle,
  XCircle,
  Warning,
  ArrowClockwise,
  QrCode,
  User,
  Ticket,
  Keyboard
} from '@phosphor-icons/react';

export const QRScanner = ({ eventId, isOpen, onClose, onCheckIn }) => {
  const { t } = useTranslation();
  const [scanning, setScanning] = useState(false);
  const [cameraError, setCameraError] = useState(null);
  const [manualInput, setManualInput] = useState('');
  const [showManualInput, setShowManualInput] = useState(false);
  const [lastResult, setLastResult] = useState(null);
  const [processing, setProcessing] = useState(false);
  
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const scanIntervalRef = useRef(null);

  const startCamera = useCallback(async () => {
    try {
      setCameraError(null);
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' }
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
        setScanning(true);
        startScanning();
      }
    } catch (error) {
      console.error('Camera error:', error);
      setCameraError('Unable to access camera. Please check permissions or use manual entry.');
      setShowManualInput(true);
    }
  }, []);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (scanIntervalRef.current) {
      clearInterval(scanIntervalRef.current);
      scanIntervalRef.current = null;
    }
    setScanning(false);
  }, []);

  const startScanning = () => {
    // Use BarcodeDetector API if available
    if ('BarcodeDetector' in window) {
      const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
      
      scanIntervalRef.current = setInterval(async () => {
        if (videoRef.current && videoRef.current.readyState === 4) {
          try {
            const barcodes = await detector.detect(videoRef.current);
            if (barcodes.length > 0) {
              const qrData = barcodes[0].rawValue;
              if (qrData.startsWith('gcn-ticket:')) {
                handleQRDetected(qrData);
              }
            }
          } catch (error) {
            // Scanning failed, continue
          }
        }
      }, 200);
    } else {
      // Fallback: Show manual input option
      setCameraError('QR scanning not supported in this browser. Please use manual entry.');
      setShowManualInput(true);
    }
  };

  const handleQRDetected = async (qrData) => {
    if (processing) return;
    
    setProcessing(true);
    stopCamera();
    
    try {
      const response = await eventsAPI.verifyQRCode(eventId, {
        qr_code: qrData,
        auto_checkin: true
      });
      
      setLastResult(response.data);
      
      if (response.data.valid && response.data.checked_in) {
        toast.success(`${response.data.ticket.holder_name} checked in!`);
        if (onCheckIn) onCheckIn();
      } else if (response.data.valid && response.data.already_checked_in) {
        toast.info(`${response.data.ticket.holder_name} was already checked in`);
      } else if (!response.data.valid) {
        toast.error(response.data.error || t('toast.invalid_ticket'));
      }
    } catch (error) {
      toast.error(t('toast.failed_to_verify_ticket'));
      setLastResult({
        valid: false,
        error: 'Verification failed',
        error_type: 'network_error'
      });
    } finally {
      setProcessing(false);
    }
  };

  const handleManualSubmit = async (e) => {
    e.preventDefault();
    if (!manualInput.trim()) return;
    
    await handleQRDetected(manualInput.trim());
    setManualInput('');
  };

  const handleReset = () => {
    setLastResult(null);
    setManualInput('');
    setShowManualInput(false);
    setCameraError(null);
    startCamera();
  };

  useEffect(() => {
    if (isOpen) {
      startCamera();
    } else {
      stopCamera();
      setLastResult(null);
    }
    
    return () => {
      stopCamera();
    };
  }, [isOpen, startCamera, stopCamera]);

  const ResultDisplay = () => {
    if (!lastResult) return null;
    
    const { valid, checked_in, already_checked_in, ticket, error, error_type } = lastResult;
    
    if (!valid) {
      return (
        <div className="text-center py-6">
          <div className="w-20 h-20 rounded-full bg-red-100 flex items-center justify-center mx-auto mb-4">
            <XCircle size={48} weight="fill" className="text-red-500" />
          </div>
          <h3 className="text-lg font-semibold text-red-600 mb-2">Invalid Ticket</h3>
          <p className="text-slate-600 text-sm mb-4">{error}</p>
          {ticket && (
            <div className="bg-slate-50 rounded-lg p-4 text-left">
              <p className="font-medium">{ticket.holder_name}</p>
              <p className="text-sm text-slate-500">{ticket.tier_name}</p>
              <p className="text-xs text-red-500 mt-1 capitalize">{ticket.status}</p>
            </div>
          )}
          <Button onClick={handleReset} className="mt-4">
            <ArrowClockwise size={18} className="mr-2" />
            Scan Another
          </Button>
        </div>
      );
    }
    
    if (already_checked_in) {
      return (
        <div className="text-center py-6">
          <div className="w-20 h-20 rounded-full bg-amber-100 flex items-center justify-center mx-auto mb-4">
            <Warning size={48} weight="fill" className="text-amber-500" />
          </div>
          <h3 className="text-lg font-semibold text-amber-600 mb-2">Already Checked In</h3>
          <p className="text-slate-600 text-sm mb-4">
            This attendee was already checked in at {new Date(lastResult.checked_in_at).toLocaleTimeString()}
          </p>
          {ticket && (
            <div className="bg-slate-50 rounded-lg p-4 text-left">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-amber-200 flex items-center justify-center">
                  <User size={24} className="text-amber-700" />
                </div>
                <div>
                  <p className="font-medium">{ticket.holder_name}</p>
                  <p className="text-sm text-slate-500">{ticket.holder_email}</p>
                </div>
              </div>
              <div className="mt-3 flex items-center gap-2">
                {ticket.holder_sector && <SectorBadge sector={ticket.holder_sector} />}
                <span className="text-sm text-slate-600">{ticket.tier_name}</span>
              </div>
            </div>
          )}
          <Button onClick={handleReset} className="mt-4">
            <ArrowClockwise size={18} className="mr-2" />
            Scan Another
          </Button>
        </div>
      );
    }
    
    return (
      <div className="text-center py-6">
        <div className="w-20 h-20 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4 animate-bounce-once">
          <CheckCircle size={48} weight="fill" className="text-green-500" />
        </div>
        <h3 className="text-lg font-semibold text-green-600 mb-2">Checked In!</h3>
        {ticket && (
          <div className="bg-green-50 rounded-lg p-4 text-left border border-green-200">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-green-200 flex items-center justify-center">
                <User size={28} className="text-green-700" />
              </div>
              <div>
                <p className="font-semibold text-slate-900">{ticket.holder_name}</p>
                <p className="text-sm text-slate-600">{ticket.holder_email}</p>
              </div>
            </div>
            <div className="mt-3 flex items-center gap-2 flex-wrap">
              {ticket.holder_sector && <SectorBadge sector={ticket.holder_sector} />}
              <span className="px-2 py-1 bg-white rounded text-sm text-slate-600 border">
                <Ticket size={14} className="inline mr-1" />
                {ticket.tier_name}
              </span>
              <span className="px-2 py-1 bg-white rounded text-xs text-slate-500 border capitalize">
                {ticket.access_level} Access
              </span>
            </div>
          </div>
        )}
        <Button onClick={handleReset} className="mt-6 bg-green-600 hover:bg-green-700">
          <ArrowClockwise size={18} className="mr-2" />
          Scan Next Attendee
        </Button>
      </div>
    );
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md" aria-describedby="qr-scanner-description">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <QrCode size={24} />
            QR Code Check-in
          </DialogTitle>
        </DialogHeader>
        <p id="qr-scanner-description" className="sr-only">
          Scan attendee QR codes to check them in to the event
        </p>
        
        <div className="py-4">
          {lastResult ? (
            <ResultDisplay />
          ) : (
            <>
              {/* Camera View */}
              {!showManualInput && (
                <div className="relative aspect-square bg-black rounded-lg overflow-hidden mb-4">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="w-full h-full object-cover"
                  />
                  <canvas ref={canvasRef} className="hidden" />
                  
                  {/* Scanning overlay */}
                  {scanning && (
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="w-48 h-48 border-2 border-white rounded-lg relative">
                        <div className="absolute top-0 left-0 w-6 h-6 border-t-4 border-l-4 border-green-400 rounded-tl-lg" />
                        <div className="absolute top-0 right-0 w-6 h-6 border-t-4 border-r-4 border-green-400 rounded-tr-lg" />
                        <div className="absolute bottom-0 left-0 w-6 h-6 border-b-4 border-l-4 border-green-400 rounded-bl-lg" />
                        <div className="absolute bottom-0 right-0 w-6 h-6 border-b-4 border-r-4 border-green-400 rounded-br-lg" />
                        <div className="absolute inset-0 flex items-center">
                          <div className="w-full h-0.5 bg-green-400 animate-scan" />
                        </div>
                      </div>
                    </div>
                  )}
                  
                  {/* Camera error */}
                  {cameraError && (
                    <div className="absolute inset-0 flex items-center justify-center bg-slate-900/80">
                      <div className="text-center p-4">
                        <CameraSlash size={48} className="text-slate-400 mx-auto mb-2" />
                        <p className="text-white text-sm">{cameraError}</p>
                      </div>
                    </div>
                  )}
                  
                  {/* Processing overlay */}
                  {processing && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white" />
                    </div>
                  )}
                </div>
              )}
              
              {/* Toggle manual input */}
              <Button
                variant="ghost"
                onClick={() => setShowManualInput(!showManualInput)}
                className="w-full mb-4 text-slate-600"
              >
                <Keyboard size={18} className="mr-2" />
                {showManualInput ? 'Use Camera' : 'Enter Code Manually'}
              </Button>
              
              {/* Manual input */}
              {showManualInput && (
                <form onSubmit={handleManualSubmit} className="space-y-3">
                  <Input
                    value={manualInput}
                    onChange={(e) => setManualInput(e.target.value)}
                    placeholder={t('common.pasteQrData')}
                    className="font-mono text-sm"
                    data-testid="manual-qr-input"
                  />
                  <Button type="submit" className="w-full" disabled={!manualInput.trim() || processing}>
                    {processing ? 'Verifying...' : 'Verify & Check In'}
                  </Button>
                </form>
              )}
              
              <p className="text-xs text-slate-500 text-center mt-4">
                Point your camera at an attendee's ticket QR code
              </p>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default QRScanner;
