import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import {
  Cookie,
  X,
  Gear,
  CheckCircle,
  ToggleLeft,
  ToggleRight,
  CaretDown,
  CaretUp,
} from '@phosphor-icons/react';
import { useLocation } from 'react-router-dom';

const COOKIE_CONSENT_KEY = 'gcn_cookie_consent';
const COOKIE_PREFS_KEY = 'gcn_cookie_preferences';

const DEFAULT_PREFS = {
  necessary: true,
  analytics: false,
  functional: true,
  targeting: false,
};

function Toggle({ enabled, onToggle, disabled }) {
  return (
    <span
      onClick={(e) => {
        e.stopPropagation();
        if (!disabled) onToggle();
      }}
      className={`transition-colors inline-flex ${disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer'}`}
      role="switch"
      aria-checked={enabled}
    >
      {enabled ? (
        <ToggleRight size={28} className="text-emerald-500" weight="fill" />
      ) : (
        <ToggleLeft size={28} className="text-slate-400" weight="fill" />
      )}
    </span>
  );
}

export function CookieConsentBanner() {
  const { t } = useTranslation();
  const location = useLocation();
  const [showPrefs, setShowPrefs] = useState(false);
  const [prefs, setPrefs] = useState(DEFAULT_PREFS);
  const [expanded, setExpanded] = useState(null);
  const [hasInteracted, setHasInteracted] = useState(false);
  const [showBanner, setShowBanner] = useState(false);

  useEffect(() => {
    const consent = localStorage.getItem(COOKIE_CONSENT_KEY);
    if (!consent) {
      // Delay show for smooth entrance - like Facebook/LinkedIn
      const timer = setTimeout(() => setShowBanner(true), 1000);
      return () => clearTimeout(timer);
    } else {
      // Load saved preferences
      try {
        const savedPrefs = JSON.parse(localStorage.getItem(COOKIE_PREFS_KEY) || '{}');
        setPrefs({ ...DEFAULT_PREFS, ...savedPrefs });
      } catch (e) { /* ignore */ }
      setHasInteracted(true);
    }
  }, []);

  const saveConsent = (preferences) => {
    localStorage.setItem(COOKIE_CONSENT_KEY, new Date().toISOString());
    localStorage.setItem(COOKIE_PREFS_KEY, JSON.stringify(preferences));
    setPrefs(preferences);
    setHasInteracted(true);
    setShowBanner(false);
  };

  const handleAcceptAll = () => {
    const allAccepted = { necessary: true, analytics: true, functional: true, targeting: true };
    saveConsent(allAccepted);
  };

  const handleRejectOptional = () => {
    const onlyNecessary = { necessary: true, analytics: false, functional: false, targeting: false };
    saveConsent(onlyNecessary);
  };

  const handleSavePrefs = () => {
    saveConsent(prefs);
  };

  // If user has already made a choice, don't show anything
  if (hasInteracted) {
    return null;
  }

  const categories = [
    {
      key: 'necessary',
      label: 'Strictly Necessary',
      description: 'These cookies are essential for the platform to function. They enable core features like authentication, security, and session management. They cannot be disabled.',
      required: true,
    },
    {
      key: 'functional',
      label: 'Functional',
      description: 'These cookies enable enhanced functionality and personalization, such as remembering your language preference, theme settings, and notification choices.',
      required: false,
    },
    {
      key: 'analytics',
      label: 'Performance & Analytics',
      description: 'These cookies help us understand how visitors interact with GCN by collecting anonymous usage data. This helps us improve the platform experience.',
      required: false,
    },
    {
      key: 'targeting',
      label: 'Targeting',
      description: 'GCN does not currently use advertising cookies. This category is reserved for future use and is disabled by default.',
      required: false,
    },
  ];

  // Show preferences modal - standard pattern for "Manage Options"
  if (showPrefs) {
    return (
      <>
        {/* Simple backdrop - no blur */}
        <div
          className="fixed inset-0 bg-black/40 z-[9998]"
        />
        
        {/* Preferences Modal - centered like major platforms */}
        <div
          className="fixed z-[9999] inset-0 flex items-center justify-center p-4"
          data-testid="cookie-prefs-modal"
        >
          <div className="bg-white shadow-2xl rounded-lg max-w-lg w-full max-h-[90vh] flex flex-col">
            {/* Header with close button - like Facebook */}
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-slate-900">Cookie Settings</h3>
              <button
                onClick={() => setShowPrefs(false)}
                className="p-1 rounded-full text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
              >
                <X size={20} />
              </button>
            </div>

            {/* Info text */}
            <div className="px-4 py-3 bg-slate-50 border-b border-slate-200">
              <p className="text-sm text-slate-600">
                We use cookies to enhance your browsing experience, serve personalized content, and analyze our traffic. By clicking "Accept All", you consent to our use of cookies.
              </p>
            </div>

            {/* Preferences Panel */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {categories.map((cat) => (
                <div
                  key={cat.key}
                  className="border border-slate-200 rounded-lg overflow-hidden"
                >
                  <button
                    onClick={() => setExpanded(expanded === cat.key ? null : cat.key)}
                    className="w-full flex items-center justify-between p-3 hover:bg-slate-50 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <Toggle
                        enabled={prefs[cat.key]}
                        onToggle={() => {
                          if (!cat.required) {
                            setPrefs(p => ({ ...p, [cat.key]: !p[cat.key] }));
                          }
                        }}
                        disabled={cat.required}
                      />
                      <div className="text-left">
                        <span className="text-sm font-medium text-slate-900">{cat.label}</span>
                        {cat.required && (
                          <span className="ml-2 text-[10px] text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full font-medium">
                            Required
                          </span>
                        )}
                      </div>
                    </div>
                    {expanded === cat.key ? (
                      <CaretUp size={16} className="text-slate-400" />
                    ) : (
                      <CaretDown size={16} className="text-slate-400" />
                    )}
                  </button>
                  {expanded === cat.key && (
                    <div className="px-4 pb-3 border-t border-slate-100 pt-2">
                      <p className="text-sm text-slate-600 leading-relaxed">{cat.description}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Actions - like LinkedIn/Google */}
            <div className="p-4 border-t border-slate-200 flex flex-col sm:flex-row gap-2 sm:justify-end">
              <button
                onClick={() => {
                  setShowPrefs(false);
                  handleRejectOptional();
                }}
                className="px-4 py-2 text-sm font-medium text-slate-600 hover:text-slate-900 border border-slate-300 rounded-md transition-colors"
                data-testid="cookie-reject-optional"
              >
                Reject Optional
              </button>
              <button
                onClick={handleAcceptAll}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-md transition-colors"
                data-testid="cookie-accept-all-modal"
              >
                Accept All
              </button>
              <button
                onClick={handleSavePrefs}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-md transition-colors"
                data-testid="cookie-save-prefs"
              >
                Save Preferences
              </button>
            </div>
          </div>
        </div>
      </>
    );
  }

  // Check if we're on a policy page
  const isPolicyPage = location.pathname === '/terms' || location.pathname === '/privacy' || location.pathname === '/cookies' || location.pathname === '/acceptable-use';

  // Show bottom banner - standard pattern like Facebook/LinkedIn
  if (showBanner) {
    return (
      <>
        {/* Bottom banner - no backdrop, just like major platforms */}
        <div
          className={`fixed left-0 right-0 z-[9997] bg-white border-t border-slate-300 shadow-lg ${
            isPolicyPage ? 'bottom-0' : 'bottom-0 sm:bottom-4'
          }`}
          data-testid="cookie-consent-banner"
        >
          <div className="max-w-7xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-[calc(1rem+env(safe-area-inset-bottom,0px))]">
            {/* Message - simple and clear */}
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <Cookie size={20} className="text-amber-500" />
                <span className="font-medium text-slate-900">We use cookies</span>
              </div>
              <p className="text-sm text-slate-600 leading-relaxed">
                We use cookies to improve your experience and analyze site traffic. 
                <Link to="/cookies" className="text-blue-600 hover:underline ml-1">Learn more</Link>
              </p>
            </div>

            {/* Buttons - same line, side by side - like Facebook */}
            <div className="flex flex-row gap-2 sm:flex-shrink-0">
              <button
                onClick={() => setShowPrefs(true)}
                className="px-4 py-2 text-sm font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-md border border-slate-300 transition-colors"
                data-testid="cookie-customize"
              >
                Manage Options
              </button>
              <button
                onClick={handleRejectOptional}
                className="px-4 py-2 text-sm font-medium text-slate-700 hover:text-slate-900 border border-slate-300 rounded-md transition-colors"
                data-testid="cookie-reject-all"
              >
                Reject All
              </button>
              <button
                onClick={handleAcceptAll}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-md transition-colors"
                data-testid="cookie-accept-all"
              >
                Accept All
              </button>
            </div>
          </div>
        </div>

        {/* Spacer to prevent content from being hidden */}
        <div 
          className="fixed left-0 right-0 z-[9996] h-20 sm:h-0"
          data-testid="cookie-spacer"
          style={{ height: 'calc(5rem + env(safe-area-inset-bottom, 0px))' }}
        />
      </>
    );
  }

  return null;
}

/** Small button to re-open cookie settings from footer / settings */
export function CookieSettingsButton() {
  const openSettings = () => {
    localStorage.removeItem(COOKIE_CONSENT_KEY);
    window.location.reload();
  };

  return (
    <button
      onClick={openSettings}
      className="text-sm text-blue-600 hover:text-blue-800 hover:underline flex items-center gap-1 transition-colors"
      data-testid="cookie-settings-btn"
    >
      <Cookie size={14} />
      Cookie Settings
    </button>
  );
}
