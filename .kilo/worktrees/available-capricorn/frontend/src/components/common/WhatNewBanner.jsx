import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { X, Megaphone } from '@phosphor-icons/react';
import { Button } from '../ui/button';
import { cn } from '../../lib/utils';

/**
 * What's New Banner - Shows feature announcements and updates
 * Dismissible and stored in localStorage to avoid showing repeatedly
 */
export const WhatNewBanner = ({ announcements = [] }) => {
  const { t } = useTranslation();
  const [isVisible, setIsVisible] = useState(false);
  const [currentIndex, setCurrentIndex] = useState(0);

  useEffect(() => {
    const dismissed = localStorage.getItem('gcn_whats_new_dismissed');
    const dismissedAt = dismissed ? new Date(dismissed) : null;
    
    if (!dismissedAt || (Date.now() - dismissedAt.getTime()) > (14 * 24 * 60 * 60 * 1000)) {
      setIsVisible(true);
    }
  }, []);

  const handleDismiss = () => {
    setIsVisible(false);
    localStorage.setItem('gcn_whats_new_dismissed', new Date().toISOString());
  };

  if (!isVisible || announcements.length === 0) {
    return null;
  }

  const currentAnnouncement = announcements[currentIndex];

  const handleNext = () => {
    setCurrentIndex((prev) => (prev + 1) % announcements.length);
  };

  const handlePrev = () => {
    setCurrentIndex((prev) => (prev - 1 + announcements.length) % announcements.length);
  };

  return (
    <div className="bg-gradient-to-r from-[var(--gcn-brand-primary)] to-purple-600 text-white px-4 py-3 relative overflow-hidden">
      <div className="absolute inset-0 opacity-10 pointer-events-none" style={{ backgroundImage: 'radial-gradient(rgba(255,255,255,0.3) 1px, transparent 1px)', backgroundSize: '16px 16px' }} />
      <div className="relative max-w-4xl mx-auto flex items-start gap-4">
        <div className="flex-shrink-0 pt-1">
          <Megaphone size={24} weight="fill" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="font-semibold text-lg mb-1">
                {currentAnnouncement.title || t('whatsNew.title', 'What\'s New')}
              </h3>
              <p className="text-white/90 text-sm leading-relaxed">
                {currentAnnouncement.description || currentAnnouncement.message}
              </p>
              {currentAnnouncement.link && (
                <a
                  href={currentAnnouncement.link}
                  className="inline-flex items-center gap-1 text-sm font-medium underline underline-offset-2 mt-2 hover:text-white/90 transition-colors"
                >
                  {currentAnnouncement.linkText || t('whatsNew.learnMore', 'Learn more')}
                  <span className="text-xs">→</span>
                </a>
              )}
            </div>
            <button
              onClick={handleDismiss}
              className="flex-shrink-0 p-1 hover:bg-white/10 rounded-lg transition-colors"
              aria-label={t('common.dismiss', 'Dismiss')}
            >
              <X size={20} />
            </button>
          </div>
          
          {announcements.length > 1 && (
            <div className="flex items-center gap-2 mt-3">
              <div className="flex gap-1.5">
                {announcements.map((_, idx) => (
                  <button
                    key={idx}
                    onClick={() => setCurrentIndex(idx)}
                    className={cn(
                      "w-2 h-2 rounded-full transition-all",
                      idx === currentIndex 
                        ? "bg-white scale-110" 
                        : "bg-white/40 hover:bg-white/60"
                    )}
                    aria-label={`Go to announcement ${idx + 1}`}
                  />
                ))}
              </div>
              <div className="flex gap-1">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handlePrev}
                  className="h-7 px-2 text-white hover:bg-white/10"
                >
                  ←
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleNext}
                  className="h-7 px-2 text-white hover:bg-white/10"
                >
                  →
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WhatNewBanner;
