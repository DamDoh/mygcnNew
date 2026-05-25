/**
 * Enhanced Internationalization Service
 * RTL support, locale-aware formatting, and pluralization
 */

import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import logger from './logger';

// Import locale data - All 33 languages
import ar from '../locales/ar.json';
import bg from '../locales/bg.json';
import cs from '../locales/cs.json';
import de from '../locales/de.json';
import en from '../locales/en.json';
import es from '../locales/es.json';
import fil from '../locales/fil.json';
import fr from '../locales/fr.json';
import ha from '../locales/ha.json';
import he from '../locales/he.json';
import hi from '../locales/hi.json';
import hu from '../locales/hu.json';
import kk from '../locales/kk.json';
import km from '../locales/km.json';
import ko from '../locales/ko.json';
import ky from '../locales/ky.json';
import mn from '../locales/mn.json';
import ms from '../locales/ms.json';
import ne from '../locales/ne.json';
import pl from '../locales/pl.json';
import pt from '../locales/pt.json';
import ro from '../locales/ro.json';
import ru from '../locales/ru.json';
import sw from '../locales/sw.json';
import tg from '../locales/tg.json';
import th from '../locales/th.json';
import tk from '../locales/tk.json';
import tr from '../locales/tr.json';
import uk from '../locales/uk.json';
import uz from '../locales/uz.json';
import vi from '../locales/vi.json';
import yo from '../locales/yo.json';
import zh from '../locales/zh.json';
import zu from '../locales/zu.json';

// Locale configuration - Extended for all 33 languages
const LOCALES = {
  ar: {
    code: 'ar',
    name: 'Arabic',
    nativeName: 'العربية',
    direction: 'rtl',
    currency: 'SAR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '٫',
    thousandSeparator: '٬',
    pluralRule: (n) => {
      if (n === 0) return 0;
      if (n === 1) return 1;
      if (n === 2) return 2;
      if (n % 100 >= 3 && n % 100 <= 10) return 3;
      if (n % 100 >= 11) return 4;
      return 5;
    },
  },
  bg: {
    code: 'bg',
    name: 'Bulgarian',
    nativeName: 'Български',
    direction: 'ltr',
    currency: 'BGN',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  cs: {
    code: 'cs',
    name: 'Czech',
    nativeName: 'Čeština',
    direction: 'ltr',
    currency: 'CZK',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => {
      if (n === 1) return 0;
      if (n >= 2 && n <= 4) return 1;
      return 2;
    },
  },
  de: {
    code: 'de',
    name: 'German',
    nativeName: 'Deutsch',
    direction: 'ltr',
    currency: 'EUR',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  en: {
    code: 'en',
    name: 'English',
    nativeName: 'English',
    direction: 'ltr',
    currency: 'USD',
    dateFormat: 'MM/DD/YYYY',
    timeFormat: '12h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  es: {
    code: 'es',
    name: 'Spanish',
    nativeName: 'Español',
    direction: 'ltr',
    currency: 'EUR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  fil: {
    code: 'fil',
    name: 'Filipino',
    nativeName: 'Filipino',
    direction: 'ltr',
    currency: 'PHP',
    dateFormat: 'MM/DD/YYYY',
    timeFormat: '12h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n > 1 ? 1 : 0),
  },
  fr: {
    code: 'fr',
    name: 'French',
    nativeName: 'Français',
    direction: 'ltr',
    currency: 'EUR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n > 1 ? 1 : 0),
  },
  ha: {
    code: 'ha',
    name: 'Hausa',
    nativeName: 'Hausa',
    direction: 'ltr',
    currency: 'NGN',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  he: {
    code: 'he',
    name: 'Hebrew',
    nativeName: 'עברית',
    direction: 'rtl',
    currency: 'ILS',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  hi: {
    code: 'hi',
    name: 'Hindi',
    nativeName: 'हिन्दी',
    direction: 'ltr',
    currency: 'INR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  hu: {
    code: 'hu',
    name: 'Hungarian',
    nativeName: 'Magyar',
    direction: 'ltr',
    currency: 'HUF',
    dateFormat: 'YYYY.MM.DD',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  kk: {
    code: 'kk',
    name: 'Kazakh',
    nativeName: 'Қазақша',
    direction: 'ltr',
    currency: 'KZT',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  km: {
    code: 'km',
    name: 'Khmer',
    nativeName: 'ភាសាខ្មែរ',
    direction: 'ltr',
    currency: 'KHR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => 0,
  },
  ko: {
    code: 'ko',
    name: 'Korean',
    nativeName: '한국어',
    direction: 'ltr',
    currency: 'KRW',
    dateFormat: 'YYYY.MM.DD',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => 0,
  },
  ky: {
    code: 'ky',
    name: 'Kyrgyz',
    nativeName: 'Кыргызча',
    direction: 'ltr',
    currency: 'KGS',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  mn: {
    code: 'mn',
    name: 'Mongolian',
    nativeName: 'Монгол',
    direction: 'ltr',
    currency: 'MNT',
    dateFormat: 'YYYY.MM.DD',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  ms: {
    code: 'ms',
    name: 'Malay',
    nativeName: 'Bahasa Melayu',
    direction: 'ltr',
    currency: 'MYR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => 0,
  },
  ne: {
    code: 'ne',
    name: 'Nepali',
    nativeName: 'नेपाली',
    direction: 'ltr',
    currency: 'NPR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  pl: {
    code: 'pl',
    name: 'Polish',
    nativeName: 'Polski',
    direction: 'ltr',
    currency: 'PLN',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => {
      if (n === 1) return 0;
      if (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20)) return 1;
      return 2;
    },
  },
  pt: {
    code: 'pt',
    name: 'Portuguese',
    nativeName: 'Português',
    direction: 'ltr',
    currency: 'EUR',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  ro: {
    code: 'ro',
    name: 'Romanian',
    nativeName: 'Română',
    direction: 'ltr',
    currency: 'RON',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => {
      if (n === 1) return 0;
      if (n === 0 || (n % 100 > 0 && n % 100 < 20)) return 1;
      return 2;
    },
  },
  ru: {
    code: 'ru',
    name: 'Russian',
    nativeName: 'Русский',
    direction: 'ltr',
    currency: 'RUB',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => {
      if (n % 10 === 1 && n % 100 !== 11) return 0;
      if (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20)) return 1;
      return 2;
    },
  },
  sw: {
    code: 'sw',
    name: 'Swahili',
    nativeName: 'Kiswahili',
    direction: 'ltr',
    currency: 'TZS',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  tg: {
    code: 'tg',
    name: 'Tajik',
    nativeName: 'Тоҷикӣ',
    direction: 'ltr',
    currency: 'TJS',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  th: {
    code: 'th',
    name: 'Thai',
    nativeName: 'ไทย',
    direction: 'ltr',
    currency: 'THB',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => 0,
  },
  tk: {
    code: 'tk',
    name: 'Turkmen',
    nativeName: 'Türkmençe',
    direction: 'ltr',
    currency: 'TMT',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  tr: {
    code: 'tr',
    name: 'Turkish',
    nativeName: 'Türkçe',
    direction: 'ltr',
    currency: 'TRY',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  uk: {
    code: 'uk',
    name: 'Ukrainian',
    nativeName: 'Українська',
    direction: 'ltr',
    currency: 'UAH',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => {
      if (n % 10 === 1 && n % 100 !== 11) return 0;
      if (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20)) return 1;
      return 2;
    },
  },
  uz: {
    code: 'uz',
    name: 'Uzbek',
    nativeName: 'Oʻzbekcha',
    direction: 'ltr',
    currency: 'UZS',
    dateFormat: 'DD.MM.YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: ' ',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  vi: {
    code: 'vi',
    name: 'Vietnamese',
    nativeName: 'Tiếng Việt',
    direction: 'ltr',
    currency: 'VND',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: ',',
    thousandSeparator: '.',
    pluralRule: (n) => 0,
  },
  yo: {
    code: 'yo',
    name: 'Yoruba',
    nativeName: 'Yorùbá',
    direction: 'ltr',
    currency: 'NGN',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
  zh: {
    code: 'zh',
    name: 'Chinese',
    nativeName: '中文',
    direction: 'ltr',
    currency: 'CNY',
    dateFormat: 'YYYY-MM-DD',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => 0,
  },
  zu: {
    code: 'zu',
    name: 'Zulu',
    nativeName: 'Zulu',
    direction: 'ltr',
    currency: 'ZAR',
    dateFormat: 'YYYY/MM/DD',
    timeFormat: '24h',
    decimalSeparator: '.',
    thousandSeparator: ',',
    pluralRule: (n) => (n !== 1 ? 1 : 0),
  },
};

class I18nEnhanced {
  constructor() {
    this.currentLocale = null;
    this.rtlLocales = Object.entries(LOCALES)
      .filter(([_, config]) => config.direction === 'rtl')
      .map(([code]) => code);
    this.isInitialized = false;
  }

  /**
   * Initialize i18n with enhanced features
   */
  async init() {
    if (this.isInitialized) {
      return;
    }

    // Initialize i18next
    await i18n
      .use(LanguageDetector)
      .use(initReactI18next)
      .init({
        resources: {
          ar: { translation: ar },
          bg: { translation: bg },
          cs: { translation: cs },
          de: { translation: de },
          en: { translation: en },
          es: { translation: es },
          fil: { translation: fil },
          fr: { translation: fr },
          ha: { translation: ha },
          he: { translation: he },
          hi: { translation: hi },
          hu: { translation: hu },
          kk: { translation: kk },
          km: { translation: km },
          ko: { translation: ko },
          ky: { translation: ky },
          mn: { translation: mn },
          ms: { translation: ms },
          ne: { translation: ne },
          pl: { translation: pl },
          pt: { translation: pt },
          ro: { translation: ro },
          ru: { translation: ru },
          sw: { translation: sw },
          tg: { translation: tg },
          th: { translation: th },
          tk: { translation: tk },
          tr: { translation: tr },
          uk: { translation: uk },
          uz: { translation: uz },
          vi: { translation: vi },
          yo: { translation: yo },
          zh: { translation: zh },
          zu: { translation: zu },
        },
        fallbackLng: 'en',
        debug: process.env.NODE_ENV === 'development',
        interpolation: {
          escapeValue: false,
        },
        detection: {
          order: ['localStorage', 'navigator', 'htmlTag', 'cookie'],
          caches: ['localStorage'],
        },
        react: {
          useSuspense: false,
        },
      });

    this.currentLocale = i18n.language;
    this.isInitialized = true;

    // Apply RTL/LTR layout
    this.applyDirection();

    // Listen for language changes
    i18n.on('languageChanged', (lng) => {
      this.currentLocale = lng;
      this.applyDirection();
      this.updateDocumentLocale();
    });

    logger.info('i18n enhanced initialized');
  }

  /**
   * Apply direction (RTL/LTR) to document
   */
  applyDirection() {
    const direction = this.getDirection();
    document.documentElement.dir = direction;
    document.documentElement.lang = this.currentLocale;

    // Add RTL class for CSS styling
    if (direction === 'rtl') {
      document.documentElement.classList.add('rtl');
      document.documentElement.classList.remove('ltr');
    } else {
      document.documentElement.classList.add('ltr');
      document.documentElement.classList.remove('rtl');
    }
  }

  /**
   * Update document locale
   */
  updateDocumentLocale() {
    document.documentElement.lang = this.currentLocale;
  }

  /**
   * Get current direction
   * @returns {string} 'ltr' or 'rtl'
   */
  getDirection() {
    return LOCALES[this.currentLocale]?.direction || 'ltr';
  }

  /**
   * Check if current locale is RTL
   * @returns {boolean} Is RTL
   */
  isRTL() {
    return this.getDirection() === 'rtl';
  }

  /**
   * Change language
   * @param {string} lng - Language code
   */
  async changeLanguage(lng) {
    if (!LOCALES[lng]) {
      logger.warn(`Locale ${lng} not supported`);
      return;
    }

    await i18n.changeLanguage(lng);
    this.currentLocale = lng;
    
    // Persist preference
    localStorage.setItem('preferredLocale', lng);
    
    logger.info(`Language changed to ${lng}`);
  }

  /**
   * Format number according to locale
   * @param {number} number - Number to format
   * @param {Object} options - Format options
   * @returns {string} Formatted number
   */
  formatNumber(number, options = {}) {
    const locale = this.currentLocale;
    const config = LOCALES[locale] || LOCALES.en;

    return new Intl.NumberFormat(locale, {
      minimumFractionDigits: options.minimumFractionDigits,
      maximumFractionDigits: options.maximumFractionDigits,
      useGrouping: options.useGrouping !== false,
    }).format(number);
  }

  /**
   * Format currency according to locale
   * @param {number} amount - Amount to format
   * @param {string} currency - Currency code (optional)
   * @returns {string} Formatted currency
   */
  formatCurrency(amount, currency = null) {
    const locale = this.currentLocale;
    const config = LOCALES[locale] || LOCALES.en;
    const currencyCode = currency || config.currency;

    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  }

  /**
   * Format date according to locale
   * @param {Date|string} date - Date to format
   * @param {Object} options - Format options
   * @returns {string} Formatted date
   */
  formatDate(date, options = {}) {
    const locale = this.currentLocale;
    const config = LOCALES[locale] || LOCALES.en;

    const dateObj = typeof date === 'string' ? new Date(date) : date;

    if (options.format === 'relative') {
      return this.formatRelativeTime(dateObj);
    }

    return new Intl.DateTimeFormat(locale, {
      year: options.year || 'numeric',
      month: options.month || 'short',
      day: options.day || 'numeric',
      hour: options.hour,
      minute: options.minute,
      second: options.second,
    }).format(dateObj);
  }

  /**
   * Format relative time
   * @param {Date} date - Date to format
   * @returns {string} Relative time string
   */
  formatRelativeTime(date) {
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    const t = i18n.getFixedT(this.currentLocale);

    if (seconds < 60) {
      return t('common.justNow');
    } else if (minutes < 60) {
      return t('common.minutesAgo', { count: minutes });
    } else if (hours < 24) {
      return t('common.hoursAgo', { count: hours });
    } else if (days < 7) {
      return t('common.daysAgo', { count: days });
    } else {
      return this.formatDate(date);
    }
  }

  /**
   * Get plural form
   * @param {string} key - Translation key
   * @param {number} count - Count
   * @returns {string} Pluralized translation
   */
  pluralize(key, count) {
    const locale = this.currentLocale;
    const config = LOCALES[locale] || LOCALES.en;
    const pluralRule = config.pluralRule;
    const pluralForm = pluralRule(count);

    return i18n.t(key, { 
      count,
      pluralForm,
      defaultValue: i18n.t(key, { count })
    });
  }

  /**
   * Get available locales
   * @returns {Array} Available locales
   */
  getAvailableLocales() {
    return Object.entries(LOCALES).map(([code, config]) => ({
      code,
      name: config.name,
      nativeName: config.nativeName,
      direction: config.direction,
    }));
  }

  /**
   * Get current locale info
   * @returns {Object} Locale info
   */
  getCurrentLocaleInfo() {
    return LOCALES[this.currentLocale] || LOCALES.en;
  }

  /**
   * Translate with enhanced features
   * @param {string} key - Translation key
   * @param {Object} options - Translation options
   * @returns {string} Translated string
   */
  t(key, options = {}) {
    return i18n.t(key, options);
  }

  /**
   * Check if translation exists
   * @param {string} key - Translation key
   * @returns {boolean} Exists
   */
  exists(key) {
    return i18n.exists(key);
  }

  /**
   * Add translation resources
   * @param {string} lng - Language code
   * @param {Object} resources - Translation resources
   */
  addResources(lng, resources) {
    i18n.addResources(lng, 'translation', resources);
  }

  /**
   * Get language detector
   * @returns {Object} Language detector
   */
  getDetector() {
    return i18n.services.languageDetector;
  }

  /**
   * Detect user language
   * @returns {string} Detected language
   */
  detectLanguage() {
    return this.getDetector().detect();
  }
}

// Singleton instance
export const i18nEnhanced = new I18nEnhanced();

// React hook for locale-aware formatting
export function useLocaleFormatter() {
  const locale = i18n.language;
  const config = LOCALES[locale] || LOCALES.en;

  return {
    formatNumber: (number, options) => 
      new Intl.NumberFormat(locale, options).format(number),
    formatCurrency: (amount, currency) => 
      new Intl.NumberFormat(locale, {
        style: 'currency',
        currency: currency || config.currency,
      }).format(amount),
    formatDate: (date, options) => 
      new Intl.DateTimeFormat(locale, options).format(
        typeof date === 'string' ? new Date(date) : date
      ),
    formatRelativeTime: i18nEnhanced.formatRelativeTime.bind(i18nEnhanced),
    pluralize: i18nEnhanced.pluralize.bind(i18nEnhanced),
    isRTL: i18nEnhanced.isRTL(),
    direction: i18nEnhanced.getDirection(),
  };
}

// Higher-order component for RTL support
export function withRTLSupport(WrappedComponent) {
  const ComponentWithRTL = (props) => {
    const direction = i18nEnhanced.getDirection();
    
    return (
      <div dir={direction} className={direction === 'rtl' ? 'rtl' : 'ltr'}>
        <WrappedComponent {...props} />
      </div>
    );
  };

  ComponentWithRTL.displayName = 
    `WithRTLSupport(${WrappedComponent.displayName || WrappedComponent.name || 'Component'})`;

  return ComponentWithRTL;
}

// Initialize on import
i18nEnhanced.init().catch((err) => {
  logger.error('Failed to initialize i18n enhanced:', err);
});
