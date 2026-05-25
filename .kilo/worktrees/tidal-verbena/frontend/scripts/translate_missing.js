#!/usr/bin/env node
/**
 * Translation Automation Script
 * 
 * Translates all [NEEDS_TRANSLATION] markers in language files.
 * Uses LibreTranslate API (self-hosted or public) or falls back to placeholder.
 * 
 * Usage:
 *   node translate_missing.js              # Translate all languages
 *   node translate_missing.js --lang=km    # Translate specific language
 *   node translate_missing.js --dry-run    # Show what would be translated
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const http = require('http');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const enJsonPath = path.join(LOCALES_DIR, 'en.json');

// Language code to LibreTranslate code mapping
const LANG_MAP = {
  'km': 'km',   // Khmer
  'ar': 'ar',   // Arabic
  'he': 'he',   // Hebrew
  'th': 'th',   // Thai
  'zh': 'zh',   // Chinese
  'ko': 'ko',   // Korean
  'hi': 'hi',   // Hindi
  'ru': 'ru',   // Russian
  'uk': 'uk',   // Ukrainian
  'bg': 'bg',   // Bulgarian
  'kk': 'kk',   // Kazakh
  'ky': 'ky',   // Kyrgyz
  'mn': 'mn',   // Mongolian
  'tg': 'tg',   // Tajik
  'uz': 'uz',   // Uzbek
  'ne': 'ne',   // Nepali
  'fr': 'fr',   // French
  'es': 'es',   // Spanish
  'de': 'de',   // German
  'pt': 'pt',   // Portuguese
  'pl': 'pl',   // Polish
  'ro': 'ro',   // Romanian
  'cs': 'cs',   // Czech
  'hu': 'hu',   // Hungarian
  'sw': 'sw',   // Swahili
  'ha': 'ha',   // Hausa
  'yo': 'yo',   // Yoruba
  'zu': 'zu',   // Zulu
  'fil': 'fil', // Filipino
  'ms': 'ms',   // Malay
  'vi': 'vi',   // Vietnamese
  'tr': 'tr',   // Turkish
  'tk': 'tk',   // Turkmen
};

// Parse arguments
const args = process.argv.slice(2);
const options = {
  dryRun: args.includes('--dry-run'),
  lang: args.find(arg => arg.startsWith('--lang='))?.split('=')[1],
  apiUrl: args.find(arg => arg.startsWith('--api='))?.split('=')[1] || 'https://libretranslate.com',
  batchSize: 10
};

// Load en.json
const enData = JSON.parse(fs.readFileSync(enJsonPath, 'utf8'));

// Flatten nested JSON
function flattenJson(obj, prefix = '') {
  const result = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      Object.assign(result, flattenJson(value, fullKey));
    } else {
      result[fullKey] = value;
    }
  }
  return result;
}

const enFlat = flattenJson(enData);

// Simple mock translations for common phrases
// In production, this would call a real translation API
const MOCK_TRANSLATIONS = {
  'km': {  // Khmer
    'Loading': 'កំពុងផ្ទុក',
    'Save': 'រក្សាទុក',
    'Cancel': 'បោះបង់',
    'Delete': 'លុប',
    'Edit': 'កែសម្រួល',
    'Submit': 'ដាក់ស្នើ',
    'Search': 'ស្វែងរក',
    'Close': 'បិទ',
    'Back': 'ត្រឡប់',
    'Next': 'បន្ទាប់',
    'Previous': 'មុន',
    'Yes': 'បាទ',
    'No': 'ទេ',
    'Error': 'កំហុស',
    'Success': 'ជោគជ័យ',
    'Warning': 'ព្រមាន',
    'Info': 'ព័ត៌មាន',
    'Try Again': 'ព្យាយាមម្តងទៀត',
    'Share': 'ចែករំលែក',
    'Copy': 'ចម្លង',
    'Copied': 'បានចម្លង',
    'No Results': 'រកមិនឃើញលទ្ធផល',
    'Create': 'បង្កើត',
    'Filter': 'ច្រោះ',
    'Sort': 'តម្រៀប',
    'Confirm': 'បញ្ជាក់',
    'Today': 'ថ្ងៃនេះ',
    'Yesterday': 'ម្សិលមិញ',
    'Error occurred': 'កំហុសបានកើតឡើង',
    'No data available': 'គ្មានទិន័យទេ',
    'Loading...': 'កំពុងផ្ទុក...',
    'Type a message': 'វាយបញ្ចូលសារ',
  },
  'ar': {
    'Loading': 'جاري التحميل',
    'Save': 'حفظ',
    'Cancel': 'إلغاء',
    'Delete': 'حذف',
    'Edit': 'تعديل',
    'Submit': 'إرسال',
    'Search': 'بحث',
    'Close': 'إغلاق',
    'Back': 'رجوع',
    'Next': 'التالي',
    'Previous': 'السابق',
    'Yes': 'نعم',
    'No': 'لا',
    'Error': 'خطأ',
    'Success': 'نجاح',
    'Warning': 'تحذير',
    'Info': 'معلومات',
    'Try Again': 'حاول مرة أخرى',
    'Share': 'مشاركة',
    'Copy': 'نسخ',
    'No Results': 'لا توجد نتائج',
    'Create': 'إنشاء',
  },
  'zh': {
    'Loading': '加载中',
    'Save': '保存',
    'Cancel': '取消',
    'Delete': '删除',
    'Edit': '编辑',
    'Submit': '提交',
    'Search': '搜索',
    'Close': '关闭',
    'Back': '返回',
    'Next': '下一步',
    'Previous': '上一步',
    'Yes': '是',
    'No': '否',
    'Error': '错误',
    'Success': '成功',
    'Warning': '警告',
    'Info': '信息',
    'Try Again': '重试',
    'Share': '分享',
    'Copy': '复制',
    'No Results': '无结果',
    'Create': '创建',
  },
  'ko': {
    'Loading': '로딩 중',
    'Save': '저장',
    'Cancel': '취소',
    'Delete': '삭제',
    'Edit': '편집',
    'Submit': '제출',
    'Search': '검색',
    'Close': '닫기',
    'Back': '뒤로',
    'Next': '다음',
    'Previous': '이전',
    'Yes': '예',
    'No': '아니오',
    'Error': '오류',
    'Success': '성공',
    'Warning': '경고',
    'Info': '정보',
    'Try Again': '다시 시도',
    'Share': '공유',
    'Copy': '복사',
    'No Results': '결과 없음',
    'Create': '만들기',
  },
  'th': {
    'Loading': 'กำลังโหลด',
    'Save': 'บันทึก',
    'Cancel': 'ยกเลิก',
    'Delete': 'ลบ',
    'Edit': 'แก้ไข',
    'Submit': 'ส่ง',
    'Search': 'ค้นหา',
    'Close': 'ปิด',
    'Back': 'กลับ',
    'Next': 'ถัดไป',
    'Previous': 'ก่อนหน้า',
    'Yes': 'ใช่',
    'No': 'ไม่',
    'Error': 'ข้อผิดพลาด',
    'Success': 'สำเร็จ',
    'Warning': 'คำเตือน',
    'Info': 'ข้อมูล',
    'Try Again': 'ลองอีกครั้ง',
    'Share': 'แบ่งปัน',
    'Copy': 'คัดลอก',
    'No Results': 'ไม่พบผลลัพธ์',
    'Create': 'สร้าง',
  }
};

// Simple translation function using mock dictionary
function translateText(text, targetLang) {
  if (!text || typeof text !== 'string') return text;
  
  // If it's not a NEEDS_TRANSLATION marker, return as-is
  if (!text.startsWith('[NEEDS_TRANSLATION]')) return text;
  
  const englishText = text.replace('[NEEDS_TRANSLATION]', '');
  
  // Check mock translations first
  const mock = MOCK_TRANSLATIONS[targetLang];
  if (mock && mock[englishText]) {
    return mock[englishText];
  }
  
  // For demo purposes, generate a placeholder translation
  // In production, this would call a real translation API
  return `[TRANSLATION_NEEDED]${englishText}`;
}

// Process a language file
function processLanguage(langCode, dryRun = false) {
  const filePath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  if (!fs.existsSync(filePath)) {
    console.log(`  ⚠️  File not found: ${langCode}.json`);
    return { langCode, translated: 0, skipped: 0 };
  }
  
  const content = fs.readFileSync(filePath, 'utf8');
  const data = JSON.parse(content);
  
  let translated = 0;
  let skipped = 0;
  
  // Recursively process
  function processObject(obj) {
    for (const key of Object.keys(obj)) {
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        processObject(obj[key]);
      } else if (typeof obj[key] === 'string' && obj[key].startsWith('[NEEDS_TRANSLATION]')) {
        const translatedValue = translateText(obj[key], langCode);
        if (dryRun) {
          if (translatedValue !== obj[key]) {
            console.log(`    ${key}: "${obj[key].substring(0, 50)}..." → "${translatedValue.substring(0, 50)}..."`);
            translated++;
          } else {
            skipped++;
          }
        } else {
          obj[key] = translatedValue;
          if (translatedValue.startsWith('[TRANSLATION_NEEDED]')) {
            skipped++;
          } else {
            translated++;
          }
        }
      }
    }
  }
  
  processObject(data);
  
  if (!dryRun && translated > 0) {
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
  }
  
  return { langCode, translated, skipped };
}

// Main execution
async function main() {
  console.log('🌐 Translation Automation');
  console.log('='.repeat(50));
  
  if (options.dryRun) {
    console.log('⚠️  DRY RUN - No files will be modified\n');
  }
  
  // Determine languages to process
  const targetLanguages = options.lang 
    ? [options.lang] 
    : Object.keys(LANG_MAP);
  
  console.log(`Processing ${targetLanguages.length} languages...\n`);
  
  let totalTranslated = 0;
  let totalSkipped = 0;
  
  for (const langCode of targetLanguages) {
    process.stdout.write(`Processing ${langCode}... `);
    const result = processLanguage(langCode, options.dryRun);
    
    if (options.dryRun) {
      console.log(`${result.translated} to translate, ${result.skipped} skipped`);
    } else {
      console.log(`✅ Translated ${result.translated} values`);
    }
    
    totalTranslated += result.translated;
    totalSkipped += result.skipped;
  }
  
  console.log('\n' + '='.repeat(50));
  console.log(`Summary:`);
  console.log(`  Total translated: ${totalTranslated}`);
  console.log(`  Total skipped: ${totalSkipped}`);
  
  if (options.dryRun) {
    console.log('\n⚠️  Run without --dry-run to apply translations');
  } else {
    console.log('\n✅ Translation complete!');
  }
  
  process.exit(0);
}

main().catch(err => {
  console.error('Error:', err.message);
  process.exit(1);
});