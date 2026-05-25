import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Plus, X } from '@phosphor-icons/react';
import { useAuth } from '../../context/AuthContext';
import { MobileComposeModal } from './MobileComposeModal';

const TOOLTIP_STORAGE_KEY = 'gcn_fab_tooltip_seen';
const TOOLTIP_AUTO_DISMISS_MS = 6000;

/**
 * Global Mobile Floating Action Button (FAB).
 *
 * Renders a "+" button at the bottom-right (above the bottom tab bar) on mobile
 * viewports (`md:hidden`). Clicking it opens MobileComposeModal so users can
 * create a post from anywhere in the app — same pattern as LinkedIn / Facebook.
 *
 * First-time users see a one-time tooltip pointing to the FAB, which
 * auto-dismisses after a few seconds or when the user taps the FAB or the ×.
 *
 * Hidden when the user is logged out or on auth / landing pages.
 */
export const MobileComposeFAB = () => {
  const location = useLocation();
  const { t } = useTranslation();
  const { isLoggedIn } = useAuth();
  const [open, setOpen] = useState(false);
  const [showTooltip, setShowTooltip] = useState(false);

  const isAuthPage =
    location.pathname === '/login' ||
    location.pathname === '/register' ||
    location.pathname === '/forgot-password' ||
    location.pathname === '/complete-profile' ||
    location.pathname.startsWith('/auth/');

  const shouldRender = isLoggedIn && !isAuthPage && location.pathname !== '/';

  // Show the tooltip once per device. Respect the persisted dismissal.
  useEffect(() => {
    if (!shouldRender) return;
    try {
      if (localStorage.getItem(TOOLTIP_STORAGE_KEY) === '1') return;
    } catch {
      return;
    }
    const showTimer = setTimeout(() => setShowTooltip(true), 900);
    const hideTimer = setTimeout(() => {
      setShowTooltip(false);
      try {
        localStorage.setItem(TOOLTIP_STORAGE_KEY, '1');
      } catch {
        // no-op
      }
    }, 900 + TOOLTIP_AUTO_DISMISS_MS);
    return () => {
      clearTimeout(showTimer);
      clearTimeout(hideTimer);
    };
  }, [shouldRender]);

  const dismissTooltip = () => {
    setShowTooltip(false);
    try {
      localStorage.setItem(TOOLTIP_STORAGE_KEY, '1');
    } catch {
      // no-op
    }
  };

  const handleFabClick = () => {
    dismissTooltip();
    setOpen(true);
  };

  if (!shouldRender) return null;

  return (
    <>
      {/* One-time onboarding tooltip */}
      {showTooltip && (
        <div
          data-testid="mobile-compose-fab-tooltip"
          className="md:hidden fixed right-4 bottom-[calc(12rem+env(safe-area-inset-bottom,0px))] z-50 max-w-[calc(100vw-2rem)] rounded-xl bg-slate-900 text-white px-3.5 py-2.5 shadow-xl shadow-slate-900/40 flex items-center gap-2 animate-[fadeInUp_0.4s_ease-out]"
          role="status"
        >
          <span className="text-sm font-medium whitespace-nowrap">
            {t('feed.fabTooltip', { defaultValue: 'Tap to create a new post' })}
          </span>
          <button
            type="button"
            onClick={dismissTooltip}
            aria-label={t('common.dismiss', { defaultValue: 'Dismiss' })}
            className="flex-shrink-0 h-11 w-11 rounded-full hover:bg-white/10 flex items-center justify-center min-w-[44px] min-h-[44px]"
          >
            <X size={18} weight="bold" />
          </button>
          {/* Arrow pointing down to the FAB */}
          <span className="absolute -bottom-1.5 right-7 h-3 w-3 rotate-45 bg-slate-900" />
        </div>
      )}

      <button
        type="button"
        onClick={handleFabClick}
        aria-label={t('feed.composePost', { defaultValue: 'Create post' })}
        data-testid="mobile-compose-fab"
        className="md:hidden fixed right-4 bottom-[calc(6rem+env(safe-area-inset-bottom,0px))] z-40 h-14 w-14 rounded-full bg-[var(--gcn-brand-primary)] text-white shadow-lg shadow-slate-900/30 flex items-center justify-center hover:scale-105 active:scale-95 transition-transform"
      >
        <Plus size={26} weight="bold" />
      </button>

      <MobileComposeModal isOpen={open} onClose={() => setOpen(false)} />
    </>
  );
};

export default MobileComposeFAB;
