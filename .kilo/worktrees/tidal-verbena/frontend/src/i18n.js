import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

// Import translations
import en from './locales/en.json';
import es from './locales/es.json';
import pt from './locales/pt.json';
import fr from './locales/fr.json';
import hi from './locales/hi.json';
import km from './locales/km.json';
import fil from './locales/fil.json';
import ms from './locales/ms.json';
import mn from './locales/mn.json';
import th from './locales/th.json';
import de from './locales/de.json';
import vi from './locales/vi.json';
import ko from './locales/ko.json';
import zh from './locales/zh.json';
import ru from './locales/ru.json';
import uk from './locales/uk.json';
import pl from './locales/pl.json';
import ro from './locales/ro.json';
import cs from './locales/cs.json';
import hu from './locales/hu.json';
import bg from './locales/bg.json';
import sw from './locales/sw.json';
import ar from './locales/ar.json';
import ha from './locales/ha.json';
import yo from './locales/yo.json';
import zu from './locales/zu.json';
import he from './locales/he.json';
import tr from './locales/tr.json';
import kk from './locales/kk.json';
import uz from './locales/uz.json';
import ky from './locales/ky.json';
import tk from './locales/tk.json';
import tg from './locales/tg.json';
import ne from './locales/ne.json';

const resources = {
  ar: { translation: ar },
  bg: { translation: bg },
  zh: { translation: zh },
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
  zu: { translation: zu }
};

// Language metadata for UI display
export const languages = [
  { code: 'ar', name: 'Arabic', nativeName: 'العربية', flag: '🇸🇦' },
  { code: 'bg', name: 'Bulgarian', nativeName: 'Български', flag: '🇧🇬' },
  { code: 'zh', name: 'Chinese', nativeName: '中文', flag: '🇨🇳' },
  { code: 'cs', name: 'Czech', nativeName: 'Čeština', flag: '🇨🇿' },
  { code: 'de', name: 'German', nativeName: 'Deutsch', flag: '🇩🇪' },
  { code: 'en', name: 'English', nativeName: 'English', flag: '🇬🇧' },
  { code: 'es', name: 'Spanish', nativeName: 'Español', flag: '🇪🇸' },
  { code: 'fil', name: 'Filipino', nativeName: 'Filipino', flag: '🇵🇭' },
  { code: 'fr', name: 'French', nativeName: 'Français', flag: '🇫🇷' },
  { code: 'ha', name: 'Hausa', nativeName: 'Hausa', flag: '��🇬' },
  { code: 'he', name: 'Hebrew', nativeName: 'עברית', flag: '🇮🇱' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', flag: '🇮🇳' },
  { code: 'hu', name: 'Hungarian', nativeName: 'Magyar', flag: '🇭🇺' },
  { code: 'kk', name: 'Kazakh', nativeName: 'Қазақша', flag: '🇰🇿' },
  { code: 'km', name: 'Khmer', nativeName: 'ខ្មែរ', flag: '🇰🇭' },
  { code: 'ko', name: 'Korean', nativeName: '한국어', flag: '🇰🇷' },
  { code: 'ky', name: 'Kyrgyz', nativeName: 'Кыргызча', flag: '🇰🇬' },
  { code: 'mn', name: 'Mongolian', nativeName: 'Монгол', flag: '🇲🇳' },
  { code: 'ms', name: 'Malay', nativeName: 'Bahasa Melayu', flag: '🇧🇳' },
  { code: 'ne', name: 'Nepali', nativeName: 'नेपाली', flag: '🇳🇵' },
  { code: 'pl', name: 'Polish', nativeName: 'Polski', flag: '🇵🇱' },
  { code: 'pt', name: 'Portuguese', nativeName: 'Português', flag: '🇧🇷' },
  { code: 'ro', name: 'Romanian', nativeName: 'Română', flag: '🇷🇴' },
  { code: 'ru', name: 'Russian', nativeName: 'Русский', flag: '🇷🇺' },
  { code: 'sw', name: 'Swahili', nativeName: 'Kiswahili', flag: '🇰🇪' },
  { code: 'tg', name: 'Tajik', nativeName: 'Тоҷикӣ', flag: '🇹🇯' },
  { code: 'th', name: 'Thai', nativeName: 'ไทย', flag: '🇹🇭' },
  { code: 'tk', name: 'Turkmen', nativeName: 'Türkmençe', flag: '🇹🇲' },
  { code: 'tr', name: 'Turkish', nativeName: 'Türkçe', flag: '🇹🇷' },
  { code: 'uk', name: 'Ukrainian', nativeName: 'Українська', flag: '🇺🇦' },
  { code: 'uz', name: 'Uzbek', nativeName: 'Oʻzbekcha', flag: '🇺🇿' },
  { code: 'vi', name: 'Vietnamese', nativeName: 'Tiếng Việt', flag: '🇻🇳' },
  { code: 'yo', name: 'Yoruba', nativeName: 'Yorùbá', flag: '🇳🇬' },
  { code: 'zu', name: 'Zulu', nativeName: 'Zulu', flag: '🇿🇦' }
];

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources,
    fallbackLng: 'en',
    debug: false,
    
    interpolation: {
      escapeValue: false // React already escapes values
    },
    
    detection: {
      order: ['localStorage', 'navigator', 'htmlTag', 'cookie'],
      caches: ['localStorage'],
      lookupLocalStorage: 'gcn_language',
      lookupCookie: 'gcn_language',
      lookupSessionStorage: 'gcn_language',
      
      // Device locale detection options
      checkWhitelist: true, // Only detect if language is in whitelist
      checkBlacklist: false,
      
      // Cookie configuration
      cookieMinutes: 60 * 24 * 365, // 1 year
      cookieDomain: window.location.hostname,
      
      // User-friendly config
      cookieRotateInterval: 60 * 60 * 24 * 30, // Rotate cookie every 30 days
      htmlTag: document.documentElement
    },
    
    // Custom detector for device locale
    // This function is called after the language is detected
    // and can modify the detected language
    nonExplicitSupportedLanguages: true
  });

export default i18n;
