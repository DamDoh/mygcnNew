import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Navigation } from '../common/Navigation';
import { UserAvatar } from '../common/UserAvatar';
import { SectorBadge } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { toast } from 'sonner';
import {
  ArrowLeft,
  DownloadSimple,
  ShareNetwork,
  LinkedinLogo,
  EnvelopeSimple,
  Phone,
  Globe,
  MapPin,
  QrCode,
  Copy,
  Check,
  Wallet,
  ArrowSquareOut
} from '@phosphor-icons/react';
import { useNavigate } from 'react-router-dom';
import QRCode from 'qrcode';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';

const DigitalBusinessCardPage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const cardRef = useRef(null);
  const qrCanvasRef = useRef(null);
  
  const [copied, setCopied] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [qrCodeDataUrl, setQrCodeDataUrl] = useState('');
  const [showShareOptions, setShowShareOptions] = useState(false);
  const [cardHovered, setCardHovered] = useState(false);

  // Load user data safely with defaults
  const userData = user || {};
  const profileUrl = `${window.location.origin}/u/${userData?.id || ''}`;

  // Generate QR code on mount and when user changes
  useEffect(() => {
    if (userData?.id) {
      generateQRCode();
    }
  }, [userData?.id]);

  const generateQRCode = async () => {
    try {
      const canvas = document.createElement('canvas');
      canvas.width = 400;
      canvas.height = 400;
      
      await QRCode.toCanvas(canvas, profileUrl, {
        width: 400,
        margin: 2,
        color: {
          dark: '#0F2C59',
          light: '#FFFFFF'
        },
        errorCorrectionLevel: 'H'
      });
      
      setQrCodeDataUrl(canvas.toDataURL('image/png'));
    } catch (error) {
      console.error('QR code generation failed:', error);
      // Fallback to simple data URL
      setQrCodeDataUrl('');
    }
  };

  const handleCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(profileUrl);
      setCopied(true);
      toast.success(t('toast.profile_link_copied') || 'Profile link copied!');
      setTimeout(() => setCopied(false), 2500);
    } catch (error) {
      toast.error(t('toast.failed_to_copy_link') || 'Failed to copy link');
    }
  };

  const handleNativeShare = async () => {
    if (navigator.share && /Android|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent)) {
      try {
        await navigator.share({
          title: `${userData?.full_name || 'GCN'} - Global Council of Nations`,
          text: `Connect with ${userData?.full_name || 'me'} on the Global Council of Nations`,
          url: profileUrl
        });
        return;
      } catch (error) {
        if (error.name !== 'AbortError') {
          handleCopyLink();
        }
      }
    } else {
      setShowShareOptions(true);
    }
  };

  const handleShareVia = async (platform) => {
    const encodedUrl = encodeURIComponent(profileUrl);
    const encodedTitle = encodeURIComponent(`${userData?.full_name || 'GCN'} - Global Council of Nations`);
    const encodedText = encodeURIComponent(`Connect with ${userData?.full_name || 'me'} on GCN`);
    
    let url = '';
    
    switch (platform) {
      case 'linkedin':
        url = `https://www.linkedin.com/shareArticle?mini=true&url=${encodedUrl}&title=${encodedTitle}&summary=${encodedText}`;
        break;
      case 'twitter':
        url = `https://twitter.com/intent/tweet?url=${encodedUrl}&text=${encodedText}`;
        break;
      case 'whatsapp':
        url = `https://wa.me/?text=${encodedText}%20${encodedUrl}`;
        break;
      case 'email':
        url = `mailto:?subject=${encodedTitle}&body=${encodedText}%0A%0A${profileUrl}`;
        break;
      default:
        return;
    }
    
    window.open(url, '_blank', 'width=600,height=400');
    setShowShareOptions(false);
  };

  const handleDownloadVCard = () => {
    const sectorNameMap = {
      'A': 'Arts & Culture',
      'B': 'Business',
      'C': 'Civil Society',
      'D': 'Diplomacy',
      'E': 'Education',
      'F': 'Faith',
      'G': 'Government'
    };
    
    const vcard = `BEGIN:VCARD
VERSION:3.0
FN:${userData?.full_name || ''}
TITLE:${userData?.title || ''}
ORG:${userData?.organization || 'GCN Member'}
EMAIL:${userData?.email || ''}
URL:${profileUrl}
${userData?.linkedin_url ? `X-SOCIALPROFILE;TYPE=linkedin:${userData.linkedin_url}` : ''}
NOTE:Global Council of Nations - ${sectorNameMap[userData?.sector] || 'Global'} Leader
END:VCARD`;

    const blob = new Blob([vcard], { type: 'text/vcard' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${(userData?.full_name || 'GCN').replace(/\s+/g, '_')}_GCN_Contact.vcf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    toast.success(t('toast.contact_card_downloaded') || 'Contact card downloaded!');
  };

  const handleDownloadCardImage = async () => {
    setDownloading(true);
    try {
      // Try API first
      const response = await fetch(`${API_BASE}/api/og/profile/${userData.id}`, {
        method: 'GET',
        headers: {
          'Accept': 'image/png'
        }
      });
      
      if (response.ok) {
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `GCN_${(userData?.full_name || 'Profile').replace(/\s+/g, '_')}_Card.png`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        toast.success(t('toast.business_card_downloaded') || 'Business card downloaded!');
        setDownloading(false);
        return;
      }
    } catch (error) {
      console.warn('API download failed, using fallback');
    }
    
    // Fallback: Generate card locally
    try {
      await generateCardImage();
      toast.success(t('toast.business_card_downloaded') || 'Business card downloaded!');
    } catch (error) {
      console.error('Card generation failed:', error);
      toast.error(t('toast.failed_to_download_card') || 'Failed to download card');
    }
    setDownloading(false);
  };

  const generateCardImage = async () => {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    canvas.width = 800;
    canvas.height = 500;
    
    // Background gradient
    const gradient = ctx.createLinearGradient(0, 0, 800, 500);
    gradient.addColorStop(0, '#0F2C59');
    gradient.addColorStop(0.5, '#1a4480');
    gradient.addColorStop(1, '#0F2C59');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 800, 500);
    
    // Decorative circles
    ctx.fillStyle = 'rgba(212, 175, 55, 0.1)';
    ctx.beginPath();
    ctx.arc(700, 80, 60, 0, Math.PI * 2);
    ctx.fill();
    
    ctx.fillStyle = 'rgba(255, 255, 255, 0.05)';
    ctx.beginPath();
    ctx.arc(100, 420, 50, 0, Math.PI * 2);
    ctx.fill();
    
    // GCN Logo
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 24px "Playfair Display", serif';
    ctx.fillText('G', 50, 80);
    
    ctx.font = '14px "Manrope", sans-serif';
    ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
    ctx.fillText('Global Council of Nations', 50, 105);
    
    // Sector badge
    if (userData?.sector) {
      const sectorColors = {
        'A': '#6B4C9A', 'B': '#2A4B7C', 'C': '#B8860B',
        'D': '#2E8B57', 'E': '#B05B3B', 'F': '#9F5F80', 'G': '#4A5568'
      };
      const sectorNames = {
        'A': 'Arts & Culture', 'B': 'Business', 'C': 'Civil Society',
        'D': 'Diplomacy', 'E': 'Education', 'F': 'Faith', 'G': 'Government'
      };
      ctx.fillStyle = sectorColors[userData.sector] || '#6B7280';
      ctx.fillRect(50, 130, 180, 28);
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 11px "Manrope", sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(sectorNames[userData.sector] || userData.sector, 140, 149);
      ctx.textAlign = 'left';
    }
    
    // Name and title
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 32px "Playfair Display", serif';
    ctx.fillText(userData?.full_name || 'Full Name', 50, 200);
    
    ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
    ctx.font = '18px "Manrope", sans-serif';
    ctx.fillText(userData?.title || 'Position', 50, 230);
    
    ctx.fillStyle = 'rgba(255, 255, 255, 0.6)';
    ctx.font = '15px "Manrope", sans-serif';
    ctx.fillText(userData?.organization || 'Organization', 50, 255);
    
    // Contact info
    let yOffset = 310;
    const iconSize = 16;
    
    if (userData?.email) {
      ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
      ctx.font = '15px "Manrope", sans-serif';
      ctx.fillText(userData.email, 50, yOffset);
      yOffset += 30;
    }
    
    if (userData?.location) {
      ctx.fillStyle = 'rgba(255, 255, 255, 0.7)';
      ctx.font = '14px "Manrope", sans-serif';
      ctx.fillText(userData.location, 50, yOffset);
      yOffset += 30;
    }
    
    // QR Code placeholder area
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(500, 50, 250, 250);
    
    ctx.fillStyle = '#0F2C59';
    ctx.font = '14px "Manrope", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('SCAN TO CONNECT', 625, 180);
    ctx.fillText('gcn-leaders.net', 625, 200);
    ctx.textAlign = 'left';
    
    // Footer
    ctx.fillStyle = 'rgba(255, 255, 255, 0.4)';
    ctx.font = '11px "Manrope", sans-serif';
    ctx.fillText('Global Council of Nations - Digital Business Card', 50, 480);
    ctx.fillText('Connect with global transformation leaders', 50, 495);
    
    // Convert to blob and download
    canvas.toBlob((blob) => {
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `GCN_Card_${(userData?.full_name || 'Profile').replace(/\s+/g, '_')}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    }, 'image/png', 0.9);
  };

  if (!userData?.id) {
    return (
      <div className="min-h-screen bg-[var(--gcn-bg-base)] flex items-center justify-center">
        <div className="gcn-card p-8 text-center max-w-md mx-4">
          <Wallet size={48} className="mx-auto mb-4 text-[#D4AF37]" />
          <h2 className="text-xl font-serif font-bold text-[var(--gcn-text-primary)] mb-2">
            {t('businessCard.title') || 'Digital Business Card'}
          </h2>
          <p className="text-[var(--gcn-text-secondary)]">
            {t('auth.pleaseLogIn') || 'Please log in to view your business card'}
          </p>
          <Button
            onClick={() => navigate('/login')}
            className="w-full mt-6 bg-[var(--gcn-brand-primary)] hover:bg-[#1a4480] text-white"
          >
            {t('auth.signIn') || 'Sign In'}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)] text-[var(--gcn-text-primary)]">
      <Navigation />
      
      <main className="max-w-2xl mx-auto px-4 py-8 relative">
        {/* Header */}
        <div className="mb-8">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-[var(--gcn-text-secondary)] hover:text-[var(--gcn-text-primary)] transition-colors mb-4 group"
          >
            <ArrowLeft size={20} className="transition-transform group-hover:-translate-x-1" />
            <span className="font-medium">{t('common.back') || 'Back'}</span>
          </button>
          
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl md:text-3xl font-serif font-bold text-[var(--gcn-text-primary)] flex items-center gap-3">
                <div className="w-10 h-10 bg-gradient-to-br from-[#D4AF37] to-[#B8860B] rounded-lg flex items-center justify-center shadow-lg shadow-[#D4AF37]/20">
                  <Wallet size={20} className="text-white" />
                </div>
                {t('businessCard.title') || 'Digital Business Card'}
              </h1>
              <p className="text-[var(--gcn-text-secondary)] mt-2">
                {t('businessCard.subtitle') || 'Share your contact at events instantly'}
              </p>
            </div>
            <div className="hidden sm:block">
              <div className="w-12 h-12 bg-[var(--gcn-brand-primary)]/10 rounded-xl flex items-center justify-center">
                <QrCode size={24} className="text-[var(--gcn-brand-primary)]" />
              </div>
            </div>
          </div>
        </div>

        {/* Main Business Card */}
        <div 
          ref={cardRef}
          className="gcn-card overflow-hidden cursor-pointer group"
          onMouseEnter={() => setCardHovered(true)}
          onMouseLeave={() => setCardHovered(false)}
          onClick={handleNativeShare}
          role="button"
          tabIndex={0}
          aria-label="Tap to share business card"
        >
          {/* Premium Card Front */}
          <div className="relative bg-gradient-to-br from-[#0F2C59] via-[#1a4480] to-[#0F2C59] p-8 text-white">
            {/* Subtle animated glow */}
            <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500">
              <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-r from-transparent via-white/5 to-transparent transform -translate-x-full group-hover:translate-x-full transition-transform duration-1000"></div>
            </div>
            
            {/* Decorative corner accents */}
            <div className="absolute top-0 right-0 w-32 h-32 bg-[#D4AF37]/5 rounded-full -translate-y-1/2 translate-x-1/2 blur-xl"></div>
            <div className="absolute bottom-0 left-0 w-24 h-24 bg-white/5 rounded-full translate-y-1/2 -translate-x-1/2"></div>
            
            <div className="relative z-10">
              {/* Header: Logo & Sector */}
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 bg-white rounded-xl flex items-center justify-center shadow-lg">
                    <span className="text-[#0F2C59] font-bold text-xl font-serif">G</span>
                  </div>
                  <div>
                    <span className="font-semibold text-white/90 text-sm tracking-wide">GCN</span>
                    <p className="text-[10px] text-white/50 uppercase tracking-wider">Global Council of Nations</p>
                  </div>
                </div>
                {userData?.sector && (
                  <SectorBadge sector={userData.sector} size="small" />
                )}
              </div>

              {/* Profile Section */}
              <div className="flex items-start gap-5 mb-8">
                <div className="relative">
                  <UserAvatar 
                    user={userData} 
                    sector={userData.sector}
                    size="xl"
                    className="ring-4 ring-white/20 ring-offset-2 ring-offset-[#0F2C59] shadow-2xl"
                  />
                  <div className="absolute -bottom-1 -right-1 w-6 h-6 bg-[#D4AF37] rounded-full border-2 border-white flex items-center justify-center">
                    <div className="w-2 h-2 bg-white rounded-full"></div>
                  </div>
                </div>
                
                <div className="flex-1 pt-1">
                  <h2 className="text-2xl md:text-3xl font-serif font-bold leading-tight">
                    {userData?.full_name || 'Full Name'}
                  </h2>
                  <p className="text-[#D4AF37] font-medium mt-1">
                    {userData?.title || 'Position Title'}
                  </p>
                  <p className="text-white/60 text-sm mt-1">
                    {userData?.organization || 'Organization'}
                  </p>
                </div>
              </div>

              {/* Contact Information */}
              <div className="space-y-3">
                {(userData?.email || userData?.location || userData?.linkedin_url) && (
                  <div className="bg-white/5 rounded-xl p-4 backdrop-blur-sm">
                    {userData?.email && (
                      <div className="flex items-center gap-3 mb-2 last:mb-0">
                        <div className="w-8 h-8 bg-[#D4AF37]/20 rounded-lg flex items-center justify-center">
                          <EnvelopeSimple size={16} className="text-[#D4AF37]" />
                        </div>
                        <span className="text-sm text-white/80 truncate">{userData.email}</span>
                      </div>
                    )}
                    {userData?.location && (
                      <div className="flex items-center gap-3 mb-2 last:mb-0">
                        <div className="w-8 h-8 bg-[#D4AF37]/20 rounded-lg flex items-center justify-center">
                          <MapPin size={16} className="text-[#D4AF37]" />
                        </div>
                        <span className="text-sm text-white/80">{userData.location}</span>
                      </div>
                    )}
                    {userData?.linkedin_url && (
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 bg-[#D4AF37]/20 rounded-lg flex items-center justify-center">
                          <LinkedinLogo size={16} className="text-[#D4AF37]" />
                        </div>
                        <span className="text-sm text-white/80">LinkedIn Profile</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* QR Code Section */}
          <div className="bg-white p-6 border-t border-[var(--border-subtle)]">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-[var(--gcn-text-primary)]">
                  {t('businessCard.scanToConnect') || 'Scan to Connect'}
                </p>
                <p className="text-xs text-[var(--gcn-text-secondary)] mt-0.5">
                  {t('businessCard.tapToShare') || 'Tap card to share'}
                </p>
              </div>
              <div className="bg-[var(--gcn-bg-base)] p-3 rounded-xl shadow-inner border border-[var(--border-subtle)]">
                {qrCodeDataUrl ? (
                  <img 
                    src={qrCodeDataUrl}
                    alt={t('common.qrCodeAlt') || 'QR Code'}
                    className="w-20 h-20"
                  />
                ) : (
                  <div className="w-20 h-20 flex items-center justify-center">
                    <QrCode size={32} className="text-[var(--gcn-brand-primary)]/30" />
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Hover Indicator */}
          <div className="absolute bottom-4 right-4 flex items-center gap-2 text-white/40 opacity-0 group-hover:opacity-100 transition-opacity">
            <ShareNetwork size={16} />
            <span className="text-xs">Tap to share</span>
          </div>
        </div>

        {/* Share Panel */}
        {showShareOptions && (
          <div className="mt-4 gcn-card p-4 animate-slide-up">
            <p className="text-sm font-medium text-[var(--gcn-text-primary)] mb-3">Share via</p>
            <div className="grid grid-cols-4 gap-2">
              <button
                onClick={() => handleShareVia('linkedin')}
                className="flex flex-col items-center gap-2 p-3 rounded-xl bg-[#0077B5]/10 hover:bg-[#0077B5]/20 transition-colors group"
              >
                <LinkedinLogo size={24} className="text-[#0077B5] group-hover:scale-110 transition-transform" />
                <span className="text-xs text-[var(--gcn-text-secondary)]">LinkedIn</span>
              </button>
              <button
                onClick={() => handleShareVia('twitter')}
                className="flex flex-col items-center gap-2 p-3 rounded-xl bg-[#1DA1F2]/10 hover:bg-[#1DA1F2]/20 transition-colors group"
              >
                <svg width={24} height={24} viewBox="0 0 24 24" fill="#1DA1F2" className="group-hover:scale-110 transition-transform">
                  <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                </svg>
                <span className="text-xs text-[var(--gcn-text-secondary)]">Twitter</span>
              </button>
              <button
                onClick={() => handleShareVia('whatsapp')}
                className="flex flex-col items-center gap-2 p-3 rounded-xl bg-[#25D366]/10 hover:bg-[#25D366]/20 transition-colors group"
              >
                <svg width={24} height={24} viewBox="0 0 24 24" fill="#25D366" className="group-hover:scale-110 transition-transform">
                  <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
                </svg>
                <span className="text-xs text-[var(--gcn-text-secondary)]">WhatsApp</span>
              </button>
              <button
                onClick={() => handleShareVia('email')}
                className="flex flex-col items-center gap-2 p-3 rounded-xl bg-[var(--accent)]/10 hover:bg-[var(--accent)]/20 transition-colors group"
              >
                <EnvelopeSimple size={24} className="text-[var(--accent)] group-hover:scale-110 transition-transform" />
                <span className="text-xs text-[var(--gcn-text-secondary)]">Email</span>
              </button>
            </div>
            <button
              onClick={() => setShowShareOptions(false)}
              className="mt-3 w-full text-sm text-[var(--gcn-brand-primary)] hover:underline"
            >
              Cancel
            </button>
          </div>
        )}

        {/* Action Buttons */}
        <div className="mt-6 space-y-3">
          {/* Primary Share Button */}
          <Button
            onClick={handleNativeShare}
            className="w-full h-12 bg-gradient-to-r from-[#D4AF37] to-[#B8860B] hover:from-[#E5C76B] hover:to-[#D4AF37] text-[#0F2C59] font-semibold shadow-lg shadow-[#D4AF37]/30 hover:shadow-xl transition-all duration-300"
          >
            <ShareNetwork size={20} className="mr-2" />
            {t('shareButton.shareCard') || 'Share Card'}
          </Button>

          {/* Secondary Actions */}
          <div className="grid grid-cols-2 gap-3">
            <Button
              variant="outline"
              onClick={handleDownloadVCard}
              className="h-12 border-[var(--border)] hover:bg-[var(--accent)]/10 hover:border-[var(--accent)] transition-colors group"
            >
              <DownloadSimple size={18} className="mr-2 group-hover:scale-110 transition-transform" />
              <span className="text-sm">Download vCard</span>
            </Button>
            <Button
              variant="outline"
              onClick={handleDownloadCardImage}
              disabled={downloading}
              className="h-12 border-[var(--border)] hover:bg-[var(--accent)]/10 hover:border-[var(--accent)] transition-colors group relative overflow-hidden"
            >
              {downloading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-2 border-[var(--gcn-brand-primary)] border-t-transparent mr-2"></div>
                  <span className="text-sm">Generating...</span>
                </>
              ) : (
                <>
                  <QrCode size={18} className="mr-2 group-hover:scale-110 transition-transform" />
                  <span className="text-sm">Download Image</span>
                </>
              )}
            </Button>
          </div>

          {/* Copy Link Button */}
          <Button
            variant="ghost"
            onClick={handleCopyLink}
            className="w-full h-12 border-[var(--border)] hover:bg-[var(--accent)]/5 hover:border-[var(--accent)] transition-all group"
          >
            {copied ? (
              <span className="flex items-center justify-center text-[var(--success)]">
                <Check size={18} className="mr-2" />
                {t('toast.profile_link_copied') || 'Link Copied!'}
              </span>
            ) : (
              <span className="flex items-center justify-center text-[var(--gcn-text-secondary)] group-hover:text-[var(--gcn-text-primary)] transition-colors">
                <Copy size={18} className="mr-2" />
                Copy Profile Link
              </span>
            )}
          </Button>
        </div>

        {/* Networking Tips Section */}
        <div className="mt-8 p-5 rounded-2xl bg-[var(--card)] border border-[var(--border)]">
          <h3 className="font-serif font-bold text-[var(--gcn-text-primary)] mb-3 flex items-center gap-2">
            <div className="w-1.5 h-1.5 bg-[#D4AF37] rounded-full"></div>
            Professional Networking Tips
          </h3>
          <ul className="space-y-2 text-sm text-[var(--gcn-text-secondary)]">
            <li className="flex items-start gap-2">
              <span className="text-[#D4AF37] mt-0.5">▸</span>
              <span>Tap your card to instantly share via native device sharing</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-[#D4AF37] mt-0.5">▸</span>
              <span>Download vCard to let contacts save you with one tap</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-[#D4AF37] mt-0.5">▸</span>
              <span>Add your card image to email signatures for consistent branding</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-[#D4AF37] mt-0.5">▸</span>
              <span>Present the QR code at events for quick digital connection</span>
            </li>
          </ul>
        </div>

        {/* Profile Actions Footer */}
        <div className="mt-6 flex gap-2 justify-center">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate(`/u/${userData.id}`)}
            className="text-xs text-[var(--gcn-text-secondary)] hover:text-[var(--gcn-text-primary)] hover:bg-[var(--accent)]/10"
          >
            <ArrowSquareOut size={14} className="mr-1" />
            View Full Profile
          </Button>
          <span className="text-[var(--border)]">|</span>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/settings')}
            className="text-xs text-[var(--gcn-text-secondary)] hover:text-[var(--gcn-text-primary)] hover:bg-[var(--accent)]/10"
          >
            Edit Contact Details
          </Button>
        </div>
      </main>
    </div>
  );
};

export default DigitalBusinessCardPage;