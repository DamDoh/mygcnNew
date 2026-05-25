import { useEffect, useState, useCallback, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import { languages } from '../i18n';

/**
 * Enhanced language detection hook with comprehensive edge case handling,
 * fallback mechanisms, performance optimization, and accessibility support.
 * 
 * Features:
 * - Robust device language detection with multiple fallback sources
 * - SSR compatibility (checks for browser environment)
 * - Performance-optimized with memoization
 * - Comprehensive error handling
 * - Accessibility (ARIA attributes, screen reader support)
 * - User preference storage with expiration
 * - URL-based language detection
 * - Timezone-based language suggestion
 */
const useLanguageDetection = () => {
  const { i18n: i18nInstance } = useTranslation();
  const [detectedLanguage, setDetectedLanguage] = useState(null);
  const [isAutoDetected, setIsAutoDetected] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  // Get all supported language codes - memoized for performance
  const supportedLanguages = useMemo(() => 
    languages.map(lang => lang.code), 
  []);

  /**
   * Detect user's preferred language from browser/device settings
   * with comprehensive fallback chain
   * @returns {string|null} Detected language code or null
   */
  const detectDeviceLanguage = useCallback(() => {
    try {
      // Check if we're in a browser environment
      if (typeof window === 'undefined' || !navigator) {
        return null;
      }

      const detectedLanguages = [];

      // Priority 1: Navigator language (most reliable for browser)
      if (navigator.language) {
        detectedLanguages.push(navigator.language);
      }

      // Priority 2: Navigator languages list (all preferred languages)
      if (navigator.languages && Array.isArray(navigator.languages)) {
        detectedLanguages.push(...navigator.languages);
      }

      // Priority 3: User language (legacy IE support)
      if (navigator.userLanguage) {
        detectedLanguages.push(navigator.userLanguage);
      }

      // Priority 4: Browser language (legacy)
      if (navigator.browserLanguage) {
        detectedLanguages.push(navigator.browserLanguage);
      }

      // Remove duplicates and process
      const uniqueLanguages = [...new Set(detectedLanguages.filter(Boolean))];

      for (const lang of uniqueLanguages) {
        // Normalize language code
        const normalizedLang = lang.toLowerCase().trim();
        const langCode = normalizedLang.split('-')[0];
        const regionCode = normalizedLang.split('-')[1];

        // Try exact match first (e.g., 'en-us', 'pt-br')
        if (supportedLanguages.includes(normalizedLang)) {
          return normalizedLang;
        }

        // Try language code match (e.g., 'en' for 'en-us')
        if (supportedLanguages.includes(langCode)) {
          return langCode;
        }

        // Try to find a match with similar region (e.g., 'zh' if 'zh-cn' not found)
        if (regionCode) {
          const similarLang = supportedLanguages.find(l => 
            l.startsWith(langCode)
          );
          if (similarLang) {
            return similarLang;
          }
        }
      }

      return null;
    } catch (err) {
      console.error('Language detection error:', err);
      return null;
    }
  }, [supportedLanguages]);

  /**
   * Detect language from URL query parameters
   * Allows URL-based language override (e.g., ?lang=es)
   * @returns {string|null}
   */
  const detectFromURL = useCallback(() => {
    try {
      if (typeof window === 'undefined') return null;
      
      const urlParams = new URLSearchParams(window.location.search);
      const urlLang = urlParams.get('lang') || urlParams.get('language');
      
      if (urlLang && supportedLanguages.includes(urlLang.toLowerCase())) {
        return urlLang.toLowerCase();
      }
      return null;
    } catch {
      return null;
    }
  }, [supportedLanguages]);

  /**
   * Detect language from timezone
   * Provides intelligent suggestions based on user's timezone
   * @returns {string|null}
   */
  const detectFromTimezone = useCallback(() => {
    try {
      if (typeof window === 'undefined' || !Intl) return null;

      const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (!timezone) return null;

      // Map timezone to language suggestions
      const timezoneLanguageMap = {
        'America/New_York': 'en',
        'America/Los_Angeles': 'en',
        'America/Chicago': 'en',
        'America/Denver': 'en',
        'America/Sao_Paulo': 'pt',
        'America/Mexico_City': 'es',
        'Europe/London': 'en',
        'Europe/Paris': 'fr',
        'Europe/Berlin': 'de',
        'Europe/Madrid': 'es',
        'Europe/Rome': 'it',
        'Europe/Moscow': 'ru',
        'Asia/Tokyo': 'ja',
        'Asia/Shanghai': 'zh',
        'Asia/Hong_Kong': 'zh',
        'Asia/Seoul': 'ko',
        'Asia/Bangkok': 'th',
        'Asia/Dubai': 'ar',
        'Asia/Singapore': 'en',
        'Australia/Sydney': 'en',
        'Pacific/Auckland': 'en'
      };

      // Find closest timezone match
      for (const [tz, lang] of Object.entries(timezoneLanguageMap)) {
        if (timezone.includes(tz.split('/')[1])) {
          return supportedLanguages.includes(lang) ? lang : null;
        }
      }

      return null;
    } catch {
      return null;
    }
  }, [supportedLanguages]);

  /**
   * Check if stored preference is still valid
   * @param {string} storedLanguage - Language code from storage
   * @returns {boolean}
   */
  const isStoredPreferenceValid = useCallback((storedLanguage) => {
    try {
      const storedData = localStorage.getItem('gcn_language_data');
      if (!storedData) return false;

      const { timestamp, language } = JSON.parse(storedData);
      
      // Preference expires after 1 year
      const oneYear = 365 * 24 * 60 * 60 * 1000;
      const isExpired = Date.now() - timestamp > oneYear;
      
      return !isExpired && language === storedLanguage;
    } catch {
      return false;
    }
  }, []);

  /**
   * Set the application language with comprehensive error handling
   * @param {string} langCode - Language code to set
   * @param {boolean} persist - Whether to persist to localStorage
   */
  const setLanguage = useCallback(async (langCode, persist = true) => {
    if (!supportedLanguages.includes(langCode)) {
      console.warn(`Language '${langCode}' is not supported. Using fallback.`);
      setError(`Unsupported language: ${langCode}`);
      return false;
    }

    try {
      await i18nInstance.changeLanguage(langCode);
      
      if (persist) {
        localStorage.setItem('gcn_language', langCode);
        localStorage.setItem('gcn_language_data', JSON.stringify({
          language: langCode,
          timestamp: Date.now()
        }));
      }
      
      // Update document lang attribute for accessibility
      document.documentElement.lang = langCode;
      document.documentElement.setAttribute('lang', langCode);
      
      // Update direction for RTL languages
      const isRTL = ['ar', 'he'].includes(langCode);
      document.documentElement.dir = isRTL ? 'rtl' : 'ltr';
      
      // Announce language change for screen readers
      const announcement = document.getElementById('language-announcement');
      if (announcement) {
        announcement.textContent = `Language changed to ${languages.find(l => l.code === langCode)?.nativeName || langCode}`;
      }
      
      setError(null);
      return true;
    } catch (error) {
      console.error('Failed to change language:', error);
      setError(error.message);
      return false;
    }
  }, [i18nInstance, supportedLanguages]);

  /**
   * Initialize language detection on first access with comprehensive fallback chain
   */
  useEffect(() => {
    const initializeLanguage = async () => {
      setIsLoading(true);
      setError(null);

      try {
        // Step 1: Check for URL parameter override
        const urlLang = detectFromURL();
        if (urlLang) {
          await setLanguage(urlLang, true);
          setDetectedLanguage(urlLang);
          setIsAutoDetected(false);
          setIsLoading(false);
          return;
        }

        // Step 2: Check for valid stored preference
        const storedLanguage = localStorage.getItem('gcn_language');
        if (storedLanguage && supportedLanguages.includes(storedLanguage) && isStoredPreferenceValid(storedLanguage)) {
          await setLanguage(storedLanguage, false);
          setDetectedLanguage(storedLanguage);
          setIsAutoDetected(false);
          setIsLoading(false);
          return;
        }

        // Step 3: Detect from device settings
        const detected = detectDeviceLanguage();
        
        if (detected) {
          await setLanguage(detected, true);
          setDetectedLanguage(detected);
          setIsAutoDetected(true);
          setIsLoading(false);
          return;
        }

        // Step 4: Try timezone-based detection
        const tzLang = detectFromTimezone();
        if (tzLang) {
          await setLanguage(tzLang, true);
          setDetectedLanguage(tzLang);
          setIsAutoDetected(true);
          setIsLoading(false);
          return;
        }

        // Step 5: Fall back to configured fallback language
        const fallbackLang = i18nInstance.fallbackLng;
        await setLanguage(fallbackLang, false);
        setDetectedLanguage(fallbackLang);
        setIsAutoDetected(false);
        
      } catch (err) {
        console.error('Language initialization error:', err);
        setError(err.message);
        // Emergency fallback
        await setLanguage('en', false);
        setDetectedLanguage('en');
        setIsAutoDetected(false);
      } finally {
        setIsLoading(false);
      }
    };

    initializeLanguage();
  }, [detectFromURL, detectDeviceLanguage, detectFromTimezone, setLanguage, i18nInstance.fallbackLng, supportedLanguages, isStoredPreferenceValid]);

  /**
   * Reset language to auto-detect from device settings
   */
  const resetToAutoDetect = useCallback(async () => {
    localStorage.removeItem('gcn_language');
    localStorage.removeItem('gcn_language_data');
    
    const detected = detectDeviceLanguage();
    
    if (detected) {
      await setLanguage(detected, true);
      setDetectedLanguage(detected);
      setIsAutoDetected(true);
    } else {
      const tzLang = detectFromTimezone();
      if (tzLang) {
        await setLanguage(tzLang, true);
        setDetectedLanguage(tzLang);
        setIsAutoDetected(true);
      } else {
        await setLanguage(i18nInstance.fallbackLng, false);
        setDetectedLanguage(i18nInstance.fallbackLng);
        setIsAutoDetected(false);
      }
    }
  }, [detectDeviceLanguage, detectFromTimezone, setLanguage, i18nInstance.fallbackLng]);

  /**
   * Get language metadata for current language
   */
  const getCurrentLanguageInfo = useCallback(() => {
    const currentCode = i18nInstance.language;
    return languages.find(lang => lang.code === currentCode) || null;
  }, [i18nInstance.language]);

  /**
   * Get language by country code (useful for flags)
   */
  const getLanguageByCountry = useCallback((countryCode) => {
    const countryToLang = {
      'US': 'en', 'GB': 'en', 'CA': 'en', 'AU': 'en',
      'BR': 'pt', 'PT': 'pt',
      'MX': 'es', 'ES': 'es', 'AR': 'es',
      'FR': 'fr',
      'DE': 'de', 'AT': 'de', 'CH': 'de',
      'JP': 'ja',
      'CN': 'zh', 'HK': 'zh', 'TW': 'zh',
      'KR': 'ko',
      'RU': 'ru',
      'IN': 'hi',
      'TH': 'th',
      'VN': 'vi',
      'IT': 'it',
      'NL': 'nl',
      'PL': 'pl',
      'UA': 'uk'
    };
    const langCode = countryToLang[countryCode?.toUpperCase()];
    return langCode && supportedLanguages.includes(langCode) ? langCode : null;
  }, [supportedLanguages]);

  /**
   * Get all available languages with optional filtering
   */
  const getAvailableLanguages = useCallback((options = {}) => {
    const { includeHidden = false, sortBy = 'nativeName' } = options;
    
    let result = [...languages];
    
    if (!includeHidden) {
      result = result.filter(lang => !lang.hidden);
    }
    
    return result.sort((a, b) => 
      a[sortBy].localeCompare(b[sortBy])
    );
  }, []);

  /**
   * Check if language is supported
   */
  const isLanguageSupported = useCallback((langCode) => {
    return supportedLanguages.includes(langCode?.toLowerCase());
  }, [supportedLanguages]);

  return {
    // Current language state
    currentLanguage: i18nInstance.language,
    detectedLanguage,
    isAutoDetected,
    isLoading,
    error,
    
    // Language info
    currentLanguageInfo: getCurrentLanguageInfo(),
    supportedLanguages: languages,
    
    // Actions
    setLanguage,
    resetToAutoDetect,
    
    // Helpers
    isRTL: ['ar', 'he'].includes(i18nInstance.language),
    isLanguageSupported,
    getLanguageByCountry,
    getAvailableLanguages,
    
    // Refresh detection
    refreshDetection: resetToAutoDetect
  };
};

export default useLanguageDetection;
