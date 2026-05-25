import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../ui/dialog';
import { Input } from '../ui/input';
import { toast } from 'sonner';
import {
  ShareNetwork,
  LinkedinLogo,
  TwitterLogo,
  WhatsappLogo,
  EnvelopeSimple,
  Link,
  QrCode,
  Check,
  Copy
} from '@phosphor-icons/react';

const API_BASE = process.env.REACT_APP_BACKEND_URL || '';

export const ShareButton = ({
  title,
  description,
  url,
  ogImageUrl,
  variant = 'outline',
  size = 'default',
  className = '',
  showQR = true
}) => {
  const { t } = useTranslation();
  const [showQRDialog, setShowQRDialog] = useState(false);
  const [copied, setCopied] = useState(false);
  
  const fullUrl = url?.startsWith('http') ? url : `${window.location.origin}${url || window.location.pathname}`;
  const encodedUrl = encodeURIComponent(fullUrl);
  const encodedTitle = encodeURIComponent(title || 'Check this out on GCN');
  const encodedDesc = encodeURIComponent(description || '');
  
  const shareLinks = {
    linkedin: `https://www.linkedin.com/sharing/share-offsite/?url=${encodedUrl}`,
    twitter: `https://twitter.com/intent/tweet?url=${encodedUrl}&text=${encodedTitle}`,
    whatsapp: `https://wa.me/?text=${encodedTitle}%20${encodedUrl}`,
    email: `mailto:?subject=${encodedTitle}&body=${encodedDesc}%0A%0A${encodedUrl}`,
  };
  
  const handleNativeShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: title,
          text: description,
          url: fullUrl
        });
      } catch (error) {
        if (error.name !== 'AbortError') {
          toast.error(t('toast.failed_to_share'));
        }
      }
    }
  };
  
  const handleCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(fullUrl);
      setCopied(true);
      toast.success(t('toast.link_copied_to_clipboard'));
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      toast.error(t('toast.failed_to_copy_link'));
    }
  };
  
  const openShareLink = (platform) => {
    window.open(shareLinks[platform], '_blank', 'width=600,height=400');
  };
  
  // Generate QR code URL using a public API
  const qrCodeUrl = `https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=${encodedUrl}&bgcolor=ffffff&color=0F2C59`;
  
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant={variant} size={size} className={className} data-testid="share-btn">
            <ShareNetwork size={18} className="mr-2" />
            {t('common.share')}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-56">
          {/* Native share (mobile) */}
          {navigator.share && (
            <>
              <DropdownMenuItem onClick={handleNativeShare}>
                <ShareNetwork size={18} className="mr-3 text-slate-600" />
                {t('shareButton.shareEllipsis')}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
            </>
          )}
          
          {/* Social platforms */}
          <DropdownMenuItem onClick={() => openShareLink('linkedin')}>
            <LinkedinLogo size={18} weight="fill" className="mr-3 text-[#0077B5]" />
            Share on LinkedIn
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => openShareLink('twitter')}>
            <TwitterLogo size={18} weight="fill" className="mr-3 text-[#1DA1F2]" />
            Share on Twitter
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => openShareLink('whatsapp')}>
            <WhatsappLogo size={18} weight="fill" className="mr-3 text-[#25D366]" />
            Share on WhatsApp
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => openShareLink('email')}>
            <EnvelopeSimple size={18} className="mr-3 text-slate-600" />
            Share via Email
          </DropdownMenuItem>
          
          <DropdownMenuSeparator />
          
          {/* Copy link */}
          <DropdownMenuItem onClick={handleCopyLink}>
            {copied ? (
              <Check size={18} className="mr-3 text-green-600" />
            ) : (
              <Link size={18} className="mr-3 text-slate-600" />
            )}
            {copied ? t('common.copied') : t('shareButton.copyLink')}
          </DropdownMenuItem>
          
          {/* QR Code */}
          {showQR && (
            <DropdownMenuItem onClick={() => setShowQRDialog(true)}>
              <QrCode size={18} className="mr-3 text-slate-600" />
              {t('shareButton.showQRCode')}
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      
      {/* QR Code Dialog */}
      <Dialog open={showQRDialog} onOpenChange={setShowQRDialog}>
        <DialogContent className="sm:max-w-md" aria-describedby="share-qr-description">
          <DialogHeader>
            <DialogTitle className="text-center">{t('shareButton.shareViaQRCode')}</DialogTitle>
          </DialogHeader>
          <p id="share-qr-description" className="sr-only">
            Scan this QR code to open the shared content
          </p>
          
          <div className="flex flex-col items-center py-6">
            <div className="bg-white p-4 rounded-xl border shadow-sm">
              <img 
                src={qrCodeUrl} 
                alt={t('shareButton.qrCodeAlt')} 
                className="w-48 h-48"
              />
            </div>
            
            <p className="text-sm text-slate-600 mt-4 text-center max-w-xs">
              {title}
            </p>
            
            <div className="flex items-center gap-2 mt-4 w-full max-w-xs">
              <Input 
                value={fullUrl} 
                readOnly 
                className="text-xs"
              />
              <Button 
                variant="outline" 
                size="sm"
                onClick={handleCopyLink}
              >
                {copied ? <Check size={16} /> : <Copy size={16} />}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
};

/**
 * Compact share icon button
 */
export const ShareIconButton = ({ url, title, className = '' }) => {
  const { t } = useTranslation();
  const handleShare = async () => {
    const fullUrl = url?.startsWith('http') ? url : `${window.location.origin}${url || window.location.pathname}`;
    
    if (navigator.share) {
      try {
        await navigator.share({
          title: title || 'GCN',
          url: fullUrl
        });
      } catch (error) {
        if (error.name !== 'AbortError') {
          // Fallback to copy
          await navigator.clipboard.writeText(fullUrl);
          toast.success(t('toast.link_copied'));
        }
      }
    } else {
      await navigator.clipboard.writeText(fullUrl);
      toast.success(t('toast.link_copied'));
    }
  };
  
  return (
    <button 
      onClick={handleShare}
      className={`p-2 hover:bg-slate-100 rounded-full transition-colors ${className}`}
      title={t('common.share')}
    >
      <ShareNetwork size={18} className="text-slate-600" />
    </button>
  );
};

export default ShareButton;
