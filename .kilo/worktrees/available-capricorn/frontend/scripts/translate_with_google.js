/**
 * Google Translate Integration Script
 * 
 * This script translates all English strings in the locale files using
 * Google Translate API as a starting point, then allows human refinement.
 * 
 * Prerequisites:
 *   npm install @google-cloud/translate
 *   Set GOOGLE_APPLICATION_CREDENTIALS environment variable
 * 
 * Alternative (without API):
 *   Uses a simple lookup approach that can be replaced with actual API calls
 * 
 * Usage:
 *   node translate_with_google.js [--dry-run] [--lang=es]
 */

const fs = require('fs');
const path = require('path');

// Language mapping with Google Translate codes
const LANGUAGE_MAP = {
  'ar': { name: 'Arabic', google: 'ar' },
  'bg': { name: 'Bulgarian', google: 'bg' },
  'cs': { name: 'Czech', google: 'cs' },
  'de': { name: 'German', google: 'de' },
  'es': { name: 'Spanish', google: 'es' },
  'fil': { name: 'Filipino', google: 'fil' },
  'fr': { name: 'French', google: 'fr' },
  'ha': { name: 'Hausa', google: 'ha' },
  'he': { name: 'Hebrew', google: 'he' },
  'hi': { name: 'Hindi', google: 'hi' },
  'hu': { name: 'Hungarian', google: 'hu' },
  'kk': { name: 'Kazakh', google: 'kk' },
  'km': { name: 'Khmer', google: 'km' },
  'ko': { name: 'Korean', google: 'ko' },
  'ky': { name: 'Kyrgyz', google: 'ky' },
  'mn': { name: 'Mongolian', google: 'mn' },
  'ms': { name: 'Malay', google: 'ms' },
  'ne': { name: 'Nepali', google: 'ne' },
  'pl': { name: 'Polish', google: 'pl' },
  'pt': { name: 'Portuguese', google: 'pt' },
  'ro': { name: 'Romanian', google: 'ro' },
  'ru': { name: 'Russian', google: 'ru' },
  'sw': { name: 'Swahili', google: 'sw' },
  'tg': { name: 'Tajik', google: 'tg' },
  'th': { name: 'Thai', google: 'th' },
  'tk': { name: 'Turkmen', google: 'tk' },
  'tr': { name: 'Turkish', google: 'tr' },
  'uk': { name: 'Ukrainian', google: 'uk' },
  'uz': { name: 'Uzbek', google: 'uz' },
  'vi': { name: 'Vietnamese', google: 'vi' },
  'yo': { name: 'Yoruba', google: 'yo' },
  'zh': { name: 'Chinese', google: 'zh-CN' },
  'zu': { name: 'Zulu', google: 'zu' }
};

const LOCALES_DIR = path.join(__dirname, '../src/locales');

// Check if Google Translate API is available
let translate;
try {
  const { Translate } = require('@google-cloud/translate').v2;
  translate = new Translate();
} catch (e) {
  console.log('Note: Google Cloud Translate API not available');
  console.log('Using mock translation (replace with actual API for production)\n');
  translate = null;
}

// Mock translation function (replace with actual API for production)
async function translateText(text, targetLang) {
  if (translate) {
    try {
      const [translation] = await translate.translate(text, targetLang);
      return translation;
    } catch (e) {
      console.error('Translation error:', e.message);
      return text;
    }
  }
  
  // Mock translation - returns a placeholder for demo
  // In production, replace this with actual Google Translate API call
  // or use a different translation service
  return mockTranslate(text, targetLang);
}

// Mock translation for demo (remove in production)
function mockTranslate(text, targetLang) {
  const mockTranslations = {
    'es': {
      'Save': 'Guardar',
      'Cancel': 'Cancelar',
      'Login': 'Iniciar sesión',
      'Register': 'Registrarse',
      'Home': 'Inicio',
      'Feed': 'Muro',
      'Loading': 'Cargando',
      'Error': 'Error',
      'Success': 'Éxito'
    },
    'de': {
      'Save': 'Speichern',
      'Cancel': 'Abbrechen',
      'Login': 'Anmelden',
      'Register': 'Registrieren',
      'Home': 'Startseite',
      'Feed': 'Feed',
      'Loading': 'Laden',
      'Error': 'Fehler',
      'Success': 'Erfolg'
    },
    'fr': {
      'Save': 'Enregistrer',
      'Cancel': 'Annuler',
      'Login': 'Connexion',
      'Register': "S'inscrire",
      'Home': 'Accueil',
      'Feed': 'Fil',
      'Loading': 'Chargement',
      'Error': 'Erreur',
      'Success': 'Succès'
    },
    'zh': {
      'Save': '保存',
      'Cancel': '取消',
      'Login': '登录',
      'Register': '注册',
      'Home': '首页',
      'Feed': '动态',
      'Loading': '加载',
      'Error': '错误',
      'Success': '成功'
    },
    'ja': {
      'Save': '保存',
      'Cancel': 'キャンセル',
      'Login': 'ログイン',
      'Register': '登録',
      'Home': 'ホーム',
      'Feed': 'フィード',
      'Loading': '読み込み中',
      'Error': 'エラー',
      'Success': '成功'
    },
    'ko': {
      'Save': '저장',
      'Cancel': '취소',
      'Login': '로그인',
      'Register': '등록',
      'Home': '홈',
      'Feed': '피드',
      'Loading': '로딩',
      'Error': '오류',
      'Success': '성공'
    },
    'ar': {
      'Save': 'حفظ',
      'Cancel': 'إلغاء',
      'Login': 'تسجيل الدخول',
      'Register': 'تسجيل',
      'Home': 'الرئيسية',
      'Feed': 'المجتمع',
      'Loading': 'جار التحميل',
      'Error': 'خطأ',
      'Success': 'نجاح'
    },
    'ru': {
      'Save': 'Сохранить',
      'Cancel': 'Отмена',
      'Login': 'Войти',
      'Register': 'Регистрация',
      'Home': 'Главная',
      'Feed': 'Лента',
      'Loading': 'Загрузка',
      'Error': 'Ошибка',
      'Success': 'Успех'
    },
    'hi': {
      'Save': 'सहेजें',
      'Cancel': 'रद्द करें',
      'Login': 'लॉग इन करें',
      'Register': 'पंजीकरण',
      'Home': 'होम',
      'Feed': 'फीड',
      'Loading': 'लोड हो रहा है',
      'Error': 'त्रुटि',
      'Success': 'सफलता'
    }
  };
  
  const langMocks = mockTranslations[targetLang] || mockTranslations['es'];
  return langMocks[text] || `[${targetLang}] ${text}`;
}

// Process arguments
const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const langFilter = args.find(a => a.startsWith('--lang='))?.split('=')[1];

console.log('=== Google Translate Integration ===\n');
if (dryRun) console.log('DRY RUN MODE - No changes will be saved\n');

// Load English source
const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

// Flatten English for translation
const flatEn = {};
function flatten(obj, prefix = '') {
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof value === 'string') {
      flatEn[fullKey] = value;
    } else if (typeof value === 'object' && value !== null) {
      flatten(value, fullKey);
    }
  }
}
flatten(en);

console.log(`Total strings to translate: ${Object.keys(flatEn).length}\n`);

// Determine which languages to process
const languagesToProcess = langFilter 
  ? Object.entries(LANGUAGE_MAP).filter(([code]) => code === langFilter)
  : Object.entries(LANGUAGE_MAP);

let totalTranslated = 0;
let totalLanguages = 0;

// Process each language
async function processLanguages() {
  for (const [code, info] of languagesToProcess) {
    console.log(`Processing: ${info.name} (${code})...`);
    
    const localePath = path.join(LOCALES_DIR, code + '.json');
    let currentData = {};
    
    if (fs.existsSync(localePath)) {
      currentData = JSON.parse(fs.readFileSync(localePath, 'utf8'));
    }
    
    // Translate each string
    let translatedCount = 0;
    const translated = {};
    
    for (const [key, enValue] of Object.entries(flatEn)) {
      // Skip if already has good translation (not equal to English)
      const currentValue = getNestedValue(currentData, key);
      if (currentValue && currentValue !== enValue && currentValue !== '') {
        translated[key] = currentValue;
        continue;
      }
      
      // Translate with Google Translate
      const translatedValue = await translateText(enValue, info.google);
      translated[key] = translatedValue;
      translatedCount++;
    }
    
    // Reconstruct nested structure
    const result = {};
    for (const [key, value] of Object.entries(translated)) {
      setNestedValue(result, key, value);
    }
    
    if (!dryRun) {
      fs.writeFileSync(localePath, JSON.stringify(result, null, 2), 'utf8');
    }
    
    console.log(`  Translated: ${translatedCount} new strings`);
    totalTranslated += translatedCount;
    totalLanguages++;
  }
  
  console.log(`\n=== Summary ===`);
  console.log(`Languages processed: ${totalLanguages}`);
  console.log(`New translations: ${totalTranslated}`);
  console.log(dryRun ? '\n(DRY RUN - No files modified)' : '\nAll translations saved to /locales');
}

processLanguages().catch(console.error);

// Helper functions
function getNestedValue(obj, path) {
  return path.split('.').reduce((o, k) => (o || {})[k], obj);
}

function setNestedValue(obj, path, value) {
  const parts = path.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) current[parts[i]] = {};
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}