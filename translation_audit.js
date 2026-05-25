const fs = require('fs');
const path = require('path');
// Using regex-based extraction instead of AST parsing

// Supported languages from i18n.js
const LANGUAGES = [
  'en', 'es', 'pt', 'fr', 'hi', 'km', 'fil', 'ms', 'mn', 'th',
  'de', 'vi', 'ko', 'zh', 'ru', 'uk', 'pl', 'ro', 'cs', 'hu',
  'bg', 'sw', 'ar', 'ha', 'yo', 'zu', 'he', 'tr', 'kk', 'uz',
  'ky', 'tk', 'tg', 'ne'
];

// Paths
const SRC_DIR = path.join(__dirname, 'frontend', 'src');
const LOCALES_DIR = path.join(__dirname, 'frontend', 'src', 'locales');

// Store all found translation keys
const translationKeys = new Set();

// Walk through all JS/JSX files and extract t() calls
function walkDir(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });

  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);

    if (entry.isDirectory()) {
      // Skip node_modules, build, etc.
      if (['node_modules', 'build', '.git', 'translations'].includes(entry.name)) {
        continue;
      }
      walkDir(fullPath);
    } else if (entry.isFile() && (entry.name.endsWith('.js') || entry.name.endsWith('.jsx'))) {
      extractKeysFromFile(fullPath);
    }
  }
}

// Extract translation keys from a single file
function extractKeysFromFile(filePath) {
  try {
    const content = fs.readFileSync(filePath, 'utf8');

    // Extract t('key') and t("key") patterns
    const regex = /\bt\s*\(\s*['"`]([^'"`]+)['"`]/g;
    let match;
    while ((match = regex.exec(content)) !== null) {
      const key = match[1].trim();
      if (key && !key.includes('${') && !key.includes('}')) {
        translationKeys.add(key);
      }
    }

    // Extract t`key` template literals
    const templateRegex = /\bt\s*\(\s*`([^`]+)`/g;
    while ((match = templateRegex.exec(content)) !== null) {
      const key = match[1].trim();
      if (key) {
        translationKeys.add(key);
      }
    }

    // Also catch i18n.t('key') calls
    const i18nRegex = /i18n\.t\s*\(\s*['"`]([^'"`]+)['"`]/g;
    while ((match = i18nRegex.exec(content)) !== null) {
      const key = match[1].trim();
      if (key) {
        translationKeys.add(key);
      }
    }

  } catch (error) {
    // Silently skip files that can't be read
  }
}

// Get all keys from a JSON locale file (flatten nested structure)
function getKeysFromLocale(obj, prefix = '') {
  let keys = [];
  for (const [k, v] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      keys = keys.concat(getKeysFromLocale(v, fullKey));
    } else {
      keys.push(fullKey);
    }
  }
  return keys;
}

// Load locale data
function loadLocale(lang) {
  const filePath = path.join(LOCALES_DIR, `${lang}.json`);
  if (!fs.existsSync(filePath)) {
    return null;
  }
  return JSON.parse(fs.readFileSync(filePath, 'utf8'));
}

// Main execution
console.log('🔍 Extracting translation keys from source code...\n');
walkDir(SRC_DIR);

console.log(`📦 Found ${translationKeys.size} unique translation keys in source code.\n`);

// Load English locale as reference
const enLocale = loadLocale('en');
if (!enLocale) {
  console.error('❌ English locale (en.json) not found!');
  process.exit(1);
}
const enKeys = new Set(getKeysFromLocale(enLocale));

// Find keys used in code but missing from en.json
const missingFromEn = Array.from(translationKeys).filter(k => !enKeys.has(k));

if (missingFromEn.length > 0) {
  console.log(`⚠️  ${missingFromEn.length} keys are used in code but missing from en.json:`);
  missingFromEn.forEach(k => console.log(`   - ${k}`));
  console.log('');
}

// For each language, compare against English
console.log('🌍 Checking all language files...\n');
const results = {};

for (const lang of LANGUAGES) {
  if (lang === 'en') continue; // Already have en as reference

  const locale = loadLocale(lang);
  if (!locale) {
    console.log(`⚠️  Language ${lang}: file not found, skipping.`);
    results[lang] = { missing: translationKeys.size, available: 0 };
    continue;
  }

  const langKeys = new Set(getKeysFromLocale(locale));
  const missing = [];
  const extra = [];

  for (const key of translationKeys) {
    if (!langKeys.has(key)) {
      missing.push(key);
    }
  }

  for (const key of langKeys) {
    if (!translationKeys.has(key) && !key.startsWith('_')) {
      // Extra keys that aren't used in code (might be legacy or unused)
      // We won't count these as errors, just note them
    }
  }

  results[lang] = { missing, total: translationKeys.size };
  const coverage = ((translationKeys.size - missing.length) / translationKeys.size * 100).toFixed(1);
  console.log(`   ${lang}: ${missing.length} missing (${coverage}% coverage)`);
}

// Generate detailed report
console.log('\n📊 Detailed Report:\n');
const report = {
  totalKeysInCode: translationKeys.size,
  keysMissingFromEnglish: missingFromEn.length,
  languages: {}
};

for (const lang of LANGUAGES) {
  if (lang === 'en') continue;
  const r = results[lang];
  if (r && r.missing) {
    report.languages[lang] = {
      missingCount: r.missing.length,
      missingKeys: r.missing.slice(0, 50), // Limit to first 50 for readability
      coverage: ((r.total - r.missing.length) / r.total * 100).toFixed(1) + '%'
    };
  }
}

// Write report to file
fs.writeFileSync(
  path.join(__dirname, 'translation-audit-report.json'),
  JSON.stringify(report, null, 2)
);
console.log('✅ Full report saved to translation-audit-report.json');

// Also generate missing keys files for each language
console.log('\n📝 Generating missing keys files...');
const missingDir = path.join(__dirname, 'frontend', 'translations', 'missing');
if (!fs.existsSync(missingDir)) {
  fs.mkdirSync(missingDir, { recursive: true });
}

for (const lang of LANGUAGES) {
  if (lang === 'en') continue;
  const r = results[lang];
  if (r && r.missing && r.missing.length > 0) {
    const missingObj = {};
    for (const key of r.missing) {
      // Use English as fallback
      const enValue = getNestedValue(enLocale, key);
      missingObj[key] = enValue || `[MISSING: ${key}]`;
    }
    fs.writeFileSync(
      path.join(missingDir, `${lang}-missing.json`),
      JSON.stringify(missingObj, null, 2)
    );
    console.log(`   ${lang}: ${r.missing.length} missing keys written`);
  }
}

console.log('\n✨ Audit complete!');

// Helper to get nested value
function getNestedValue(obj, keyPath) {
  return keyPath.split('.').reduce((current, key) => current?.[key], obj);
}
