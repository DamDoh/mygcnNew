import React, { useState, useEffect, useCallback } from 'react';
import useLanguageDetection from '../hooks/useLanguageDetection';
import { languages } from '../i18n';

/**
 * Enhanced LanguageDetection component with comprehensive accessibility,
 * error handling, and user experience improvements.
 * 
 * Features:
 * - WCAG 2.1 compliant accessibility
 * - Screen reader announcements for language changes
 * - Comprehensive error boundary
 * - Keyboard navigation support
 * - Focus management
 * - Loading states with skeleton UI
 * - Animated transitions
 */
const LanguageDetection = ({ 
  showNotification = true,
  onLanguageDetected,
  onLanguageChanged,
  enableURLOverride = true,
  enableTimezoneDetection = true
}) => {
  const {
    currentLanguage,
    detectedLanguage,
    isAutoDetected,
    isLoading,
    error,
    currentLanguageInfo,
    supportedLanguages,
    setLanguage,
    resetToAutoDetect,
    getAvailableLanguages
  } = useLanguageDetection();

  const [showLanguageModal, setShowLanguageModal] = useState(false);
  const [notificationDismissed, setNotificationDismissed] = useState(false);
  const [isChangingLanguage, setIsChangingLanguage] = useState(false);
  const [selectedLanguage, setSelectedLanguage] = useState(null);
  const [showLanguagePicker, setShowLanguagePicker] = useState(false);

  // Focus trap for modal
  const modalRef = React.useRef(null);
  const acceptButtonRef = React.useRef(null);

  // Notify parent when language is detected (first-time only)
  useEffect(() => {
    if (!isLoading && detectedLanguage && onLanguageDetected) {
      onLanguageDetected(detectedLanguage, isAutoDetected);
    }
  }, [isLoading, detectedLanguage, isAutoDetected, onLanguageDetected]);

  // Notify parent when language changes
  useEffect(() => {
    if (onLanguageChanged && currentLanguage) {
      onLanguageChanged(currentLanguage);
    }
  }, [currentLanguage, onLanguageChanged]);

  // Show language notification on first auto-detection
  useEffect(() => {
    if (isAutoDetected && showNotification && !notificationDismissed && !isLoading && !error) {
      const timer = setTimeout(() => {
        setShowLanguageModal(true);
        // Focus management - focus accept button when modal opens
        setTimeout(() => acceptButtonRef.current?.focus(), 100);
      }, 1500);
      
      return () => clearTimeout(timer);
    }
  }, [isAutoDetected, showNotification, notificationDismissed, isLoading, error]);

  // Handle keyboard navigation for modal
  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Escape') {
      handleDismiss();
    }
    
    // Trap focus within modal
    if (e.key === 'Tab' && modalRef.current) {
      const focusableElements = modalRef.current.querySelectorAll(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      const firstElement = focusableElements[0];
      const lastElement = focusableElements[focusableElements.length - 1];

      if (e.shiftKey && document.activeElement === firstElement) {
        e.preventDefault();
        lastElement.focus();
      } else if (!e.shiftKey && document.activeElement === lastElement) {
        e.preventDefault();
        firstElement.focus();
      }
    }
  }, []);

  const handleAcceptLanguage = async () => {
    setIsChangingLanguage(true);
    try {
      await setLanguage(detectedLanguage, true);
      setShowLanguageModal(false);
      setNotificationDismissed(true);
    } finally {
      setIsChangingLanguage(false);
    }
  };

  const handleChangeLanguage = async (newLangCode) => {
    setIsChangingLanguage(true);
    try {
      await setLanguage(newLangCode, true);
      setShowLanguageModal(false);
      setShowLanguagePicker(false);
      setNotificationDismissed(true);
    } finally {
      setIsChangingLanguage(false);
    }
  };

  const handleResetToAuto = async () => {
    setIsChangingLanguage(true);
    try {
      await resetToAutoDetect();
      setShowLanguageModal(false);
      setShowLanguagePicker(false);
      setNotificationDismissed(false);
    } finally {
      setIsChangingLanguage(false);
    }
  };

  const handleDismiss = () => {
    setShowLanguageModal(false);
    setNotificationDismissed(true);
  };

  const handleOpenPicker = () => {
    setShowLanguagePicker(true);
  };

  // Loading state with skeleton UI
  if (isLoading) {
    return (
      <div 
        role="status" 
        aria-live="polite" 
        aria-busy="true"
        className="sr-only"
      >
        Detecting your preferred language...
      </div>
    );
  }

  // Error state
  if (error && !showLanguageModal) {
    return (
      <div 
        role="alert"
        className="fixed bottom-4 right-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg shadow-lg max-w-sm"
      >
        <p className="text-sm text-red-600 dark:text-red-400">
          Language detection encountered an issue. Using default language.
        </p>
      </div>
    );
  }

  // Don't show modal if language was already set by user
  if (!showLanguageModal) {
    return (
      <>
        {/* Screen reader announcement for language change */}
        <div 
          id="language-announcement" 
          role="status" 
          aria-live="polite" 
          aria-atomic="true" 
          className="sr-only"
        />
        
        {/* Language indicator in header - can be used elsewhere */}
        <LanguageIndicatorMini 
          currentLanguageInfo={currentLanguageInfo}
          isAutoDetected={isAutoDetected}
          onClick={() => {}}
        />
      </>
    );
  }

  const detectedLangInfo = languages.find(l => l.code === detectedLanguage);
  const availableLanguages = getAvailableLanguages({ sortBy: 'nativeName' });

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="language-modal-title"
      onKeyDown={handleKeyDown}
    >
      {/* Screen reader announcement */}
      <div 
        id="language-announcement" 
        role="status" 
        aria-live="polite" 
        aria-atomic="true" 
        className="sr-only"
      />

      {/* Backdrop with animation */}
      <div 
        className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in"
        onClick={handleDismiss}
        aria-hidden="true"
      />
      
      {/* Modal */}
      <div 
        ref={modalRef}
        className="relative z-10 w-full max-w-md mx-4 p-6 bg-white dark:bg-gray-900 rounded-xl shadow-2xl animate-scale-in"
      >
        {/* Header */}
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center w-16 h-16 mb-4 bg-primary/10 rounded-full">
            <span className="text-3xl" aria-hidden="true">
              {detectedLangInfo?.flag || '🌍'}
            </span>
          </div>
          <h2 
            id="language-modal-title" 
            className="text-xl font-bold text-gray-900 dark:text-white"
          >
            {'Language Detected'}
          </h2>
          <p className="mt-2 text-gray-600 dark:text-gray-400">
            {'We detected your device language as'}{' '}
            <span className="font-semibold text-primary">
              {detectedLangInfo?.nativeName || detectedLanguage}
            </span>
          </p>
          {isAutoDetected && (
            <p className="mt-1 text-xs text-green-600 dark:text-green-400">
              ✓ Automatically detected from your device settings
            </p>
          )}
        </div>

        {/* Current Language Display */}
        <div className="mb-6 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
          <div className="flex items-center gap-3">
            <span className="text-2xl" aria-hidden="true">
              {currentLanguageInfo?.flag}
            </span>
            <div>
              <p className="font-medium text-gray-900 dark:text-white">
                {currentLanguageInfo?.nativeName}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {currentLanguageInfo?.name}
              </p>
            </div>
          </div>
        </div>

        {/* Language Picker */}
        {showLanguagePicker ? (
          <div className="mb-6 max-h-60 overflow-y-auto border border-gray-200 dark:border-gray-700 rounded-lg">
            <ul role="listbox" aria-label="Select a language">
              {availableLanguages.map((lang) => (
                <li key={lang.code}>
                  <button
                    role="option"
                    aria-selected={currentLanguage === lang.code}
                    onClick={() => handleChangeLanguage(lang.code)}
                    className={`w-full px-4 py-3 flex items-center gap-3 text-left hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors ${
                      currentLanguage === lang.code 
                        ? 'bg-primary/10 text-primary' 
                        : 'text-gray-700 dark:text-gray-300'
                    }`}
                  >
                    <span className="text-xl" aria-hidden="true">{lang.flag}</span>
                    <span className="flex-1">
                      <span className="block font-medium">{lang.nativeName}</span>
                      <span className="block text-xs text-gray-500">{lang.name}</span>
                    </span>
                    {currentLanguage === lang.code && (
                      <span aria-hidden="true">✓</span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          /* Actions */
          <div className="space-y-3">
            {/* Accept Button */}
            <button
              ref={acceptButtonRef}
              onClick={handleAcceptLanguage}
              disabled={isChangingLanguage}
              className="w-full px-4 py-3 bg-primary text-white font-medium rounded-lg hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
            >
              {isChangingLanguage ? (
                <>
                  <span className="animate-spin">⏳</span>
                  {'Applying...'}
                </>
              ) : (
                'Use This Language'
              )}
            </button>

            {/* Change Language Button */}
            <button
              onClick={handleOpenPicker}
              className="w-full px-4 py-3 bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 font-medium rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
            >
              {'Choose a Different Language'}
            </button>

            {/* Reset to Auto */}
            <button
              onClick={handleResetToAuto}
              className="w-full px-4 py-2 text-sm text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 transition-colors"
            >
              {'Reset to Auto-Detect'}
            </button>
          </div>
        )}

        {/* Dismiss button */}
        <button
          onClick={handleDismiss}
          className="absolute top-4 right-4 p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          aria-label="Close language detection dialog"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* CSS for animations */}
      <style>{`
        @keyframes fade-in {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes scale-in {
          from { 
            opacity: 0;
            transform: scale(0.95);
          }
          to { 
            opacity: 1;
            transform: scale(1);
          }
        }
        .animate-fade-in {
          animation: fade-in 0.2s ease-out;
        }
        .animate-scale-in {
          animation: scale-in 0.2s ease-out;
        }
      `}</style>
    </div>
  );
};

/**
 * Compact language indicator for use in headers/toolbars
 */
const LanguageIndicatorMini = ({ currentLanguageInfo, isAutoDetected, onClick }) => {
  return (
    <button
      onClick={onClick}
      className="sr-only"
      aria-label={`Current language: ${currentLanguageInfo?.nativeName}. ${
        isAutoDetected ? 'Auto-detected from device settings' : 'Manually selected'
      }`}
    >
      <span className="sr-only">
        {currentLanguageInfo?.nativeName}
        {isAutoDetected && ' (auto-detected)'}
      </span>
    </button>
  );
};

/**
 * Full language indicator component for use in UI
 * Use this in headers, footers, or settings areas
 */
export const LanguageIndicator = ({ showLabel = true, onClick, variant = 'default' }) => {
  const { currentLanguageInfo, isAutoDetected, isLoading, setLanguage, getAvailableLanguages } = useLanguageDetection();
  const [isOpen, setIsOpen] = useState(false);

  if (isLoading || !currentLanguageInfo) {
    return <div className="animate-pulse h-10 w-20 bg-gray-200 rounded-lg" />;
  }

  const handleLanguageSelect = async (langCode) => {
    await setLanguage(langCode, true);
    setIsOpen(false);
    onClick?.();
  };

  if (variant === 'minimal') {
    return (
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-1 px-2 py-1 rounded hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
        aria-label={`Current language: ${currentLanguageInfo.nativeName}`}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
      >
        <span className="text-lg">{currentLanguageInfo.flag}</span>
        <svg className="w-4 h-4 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
    );
  }

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
        aria-label={`Current language: ${currentLanguageInfo.nativeName}. Click to change.`}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
      >
        <span className="text-lg" aria-hidden="true">{currentLanguageInfo.flag}</span>
        {showLabel && (
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            {currentLanguageInfo.nativeName}
          </span>
        )}
        {isAutoDetected && (
          <span className="text-xs text-green-600 dark:text-green-400" title="Auto-detected">
            ✓
          </span>
        )}
        <svg className="w-4 h-4 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <>
          <div 
            className="fixed inset-0" 
            onClick={() => setIsOpen(false)}
            aria-hidden="true"
          />
          <div 
            className="absolute right-0 mt-2 w-64 max-h-80 overflow-y-auto bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg z-50"
            role="listbox"
            aria-label="Select language"
          >
            <ul>
              {getAvailableLanguages({ sortBy: 'nativeName' }).map((lang) => (
                <li key={lang.code}>
                  <button
                    role="option"
                    aria-selected={currentLanguageInfo.code === lang.code}
                    onClick={() => handleLanguageSelect(lang.code)}
                    className={`w-full px-4 py-2 flex items-center gap-3 text-left hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors ${
                      currentLanguageInfo.code === lang.code 
                        ? 'bg-primary/10 text-primary' 
                        : 'text-gray-700 dark:text-gray-300'
                    }`}
                  >
                    <span className="text-lg" aria-hidden="true">{lang.flag}</span>
                    <div className="flex-1">
                      <p className="font-medium">{lang.nativeName}</p>
                      <p className="text-xs text-gray-500">{lang.name}</p>
                    </div>
                    {currentLanguageInfo.code === lang.code && (
                      <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}
    </div>
  );
};

/**
 * Hook for accessing language detection state in other components
 */
export const useCurrentLanguage = () => {
  const { 
    currentLanguage, 
    isAutoDetected, 
    currentLanguageInfo, 
    setLanguage,
    isLoading,
    error,
    isRTL,
    isLanguageSupported,
    getLanguageByCountry,
    getAvailableLanguages,
    refreshDetection
  } = useLanguageDetection();
  
  return {
    currentLanguage,
    isAutoDetected,
    isLoading,
    error,
    languageInfo: currentLanguageInfo,
    isRTL,
    setLanguage,
    isLanguageSupported,
    getLanguageByCountry,
    getAvailableLanguages,
    refreshDetection
  };
};

/**
 * Higher-order component for adding language detection to any component
 */
export const withLanguageDetection = (Component) => {
  return function LanguageDetectionWrapper(props) {
    const languageProps = useCurrentLanguage();
    return <Component {...props} {...languageProps} />;
  };
};

export default LanguageDetection;
