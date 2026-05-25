/**
 * Translation Workflow Generator
 * 
 * This script creates export files for human translators and prepares
 * the translation workflow using Google Translate as a starting point.
 * 
 * Usage:
 *   node generate_translation_workflow.js
 * 
 * Output:
 *   - translations/export/en.json (English source)
 *   - translations/to_translate/ (per-language JSON for translation)
 *   - translations/templates/ (translation input templates)
 *   - TRANSLATION_INSTRUCTIONS.md (guide for translators)
 */

const fs = require('fs');
const path = require('path');

// Language mapping with Google Translate codes
const LANGUAGE_MAP = {
  'ar': { name: 'Arabic', google: 'ar', dir: 'rtl' },
  'bg': { name: 'Bulgarian', google: 'bg', dir: 'ltr' },
  'cs': { name: 'Czech', google: 'cs', dir: 'ltr' },
  'de': { name: 'German', google: 'de', dir: 'ltr' },
  'es': { name: 'Spanish', google: 'es', dir: 'ltr' },
  'fil': { name: 'Filipino', google: 'fil', dir: 'ltr' },
  'fr': { name: 'French', google: 'fr', dir: 'ltr' },
  'ha': { name: 'Hausa', google: 'ha', dir: 'ltr' },
  'he': { name: 'Hebrew', google: 'he', dir: 'rtl' },
  'hi': { name: 'Hindi', google: 'hi', dir: 'ltr' },
  'hu': { name: 'Hungarian', google: 'hu', dir: 'ltr' },
  'kk': { name: 'Kazakh', google: 'kk', dir: 'ltr' },
  'km': { name: 'Khmer', google: 'km', dir: 'ltr' },
  'ko': { name: 'Korean', google: 'ko', dir: 'ltr' },
  'ky': { name: 'Kyrgyz', google: 'ky', dir: 'ltr' },
  'mn': { name: 'Mongolian', google: 'mn', dir: 'ltr' },
  'ms': { name: 'Malay', google: 'ms', dir: 'ltr' },
  'ne': { name: 'Nepali', google: 'ne', dir: 'ltr' },
  'pl': { name: 'Polish', google: 'pl', dir: 'ltr' },
  'pt': { name: 'Portuguese', google: 'pt', dir: 'ltr' },
  'ro': { name: 'Romanian', google: 'ro', dir: 'ltr' },
  'ru': { name: 'Russian', google: 'ru', dir: 'ltr' },
  'sw': { name: 'Swahili', google: 'sw', dir: 'ltr' },
  'tg': { name: 'Tajik', google: 'tg', dir: 'ltr' },
  'th': { name: 'Thai', google: 'th', dir: 'ltr' },
  'tk': { name: 'Turkmen', google: 'tk', dir: 'ltr' },
  'tr': { name: 'Turkish', google: 'tr', dir: 'ltr' },
  'uk': { name: 'Ukrainian', google: 'uk', dir: 'ltr' },
  'uz': { name: 'Uzbek', google: 'uz', dir: 'ltr' },
  'vi': { name: 'Vietnamese', google: 'vi', dir: 'ltr' },
  'yo': { name: 'Yoruba', google: 'yo', dir: 'ltr' },
  'zh': { name: 'Chinese', google: 'zh-CN', dir: 'ltr' },
  'zu': { name: 'Zulu', google: 'zu', dir: 'ltr' }
};

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const OUTPUT_DIR = path.join(__dirname, '../translations');

console.log('=== Translation Workflow Generator ===\n');

// Create output directories
const dirs = ['export', 'to_translate', 'templates', 'imported'];
dirs.forEach(d => {
  const dirPath = path.join(OUTPUT_DIR, d);
  if (!fs.existsSync(dirPath)) {
    fs.mkdirSync(dirPath, { recursive: true });
    console.log('Created: ' + dirPath);
  }
});

// Load English source
const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

// 1. Export English source
fs.writeFileSync(
  path.join(OUTPUT_DIR, 'export', 'en.json'),
  JSON.stringify(en, null, 2),
  'utf8'
);
console.log('Exported: English source (en.json)');

// 2. Create per-language translation files (flattened for easier translation)
Object.entries(LANGUAGE_MAP).forEach(([code, info]) => {
  const localePath = path.join(LOCALES_DIR, code + '.json');
  
  // Check if locale file exists
  let currentTranslations = {};
  if (fs.existsSync(localePath)) {
    currentTranslations = JSON.parse(fs.readFileSync(localePath, 'utf8'));
  }
  
  // Flatten the English source for translation
  const flattened = {};
  function flatten(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      const fullKey = prefix ? prefix + '.' + key : key;
      if (typeof value === 'string') {
        flattened[fullKey] = value;
      } else if (typeof value === 'object' && value !== null) {
        flatten(value, fullKey);
      }
    }
  }
  flatten(en);
  
  // Create translation template with current values
  const template = {
    meta: {
      language: code,
      languageName: info.name,
      direction: info.dir,
      googleCode: info.google,
      totalKeys: Object.keys(flattened).length,
      generatedAt: new Date().toISOString()
    },
    translations: {}
  };
  
  // Add current translation values (or empty if missing)
  Object.keys(flattened).forEach(key => {
    const currentValue = getNestedValue(currentTranslations, key);
    template.translations[key] = {
      source: flattened[key],
      current: currentValue || '',
      translated: currentValue !== flattened[key] && currentValue !== ''
    };
  });
  
  fs.writeFileSync(
    path.join(OUTPUT_DIR, 'to_translate', code + '.json'),
    JSON.stringify(template, null, 2),
    'utf8'
  );
  console.log('Created: Translation template for ' + info.name);
});

// 3. Create import template (for translators to fill)
const importTemplate = {
  instructions: {
    overview: 'This file is for human translators to fill in translations.',
    format: 'Each key maps to a translation string. Preserve the JSON structure.',
    important: 'Do not modify the key names, only replace the translation values.',
    googleTranslate: 'You can use Google Translate as a starting point, then refine manually.'
  },
  example: {
    'common.save': 'Guardar (Spanish)',
    'common.cancel': 'Cancelar',
    'nav.home': 'Inicio'
  }
};

fs.writeFileSync(
  path.join(OUTPUT_DIR, 'templates', 'import_template.json'),
  JSON.stringify(importTemplate, null, 2),
  'utf8'
);
console.log('Created: Import template');

// 4. Create translation instructions
const instructions = `# Translation Instructions for GCN Application

## Overview
This directory contains translation files for the Global Council of Nations (GCN) application. All 32 language files must maintain the same key structure as the English source (en.json).

## File Structure

### /export
- Contains the English source file (en.json) that serves as the reference
- All translations must map to keys in this file

### /to_translate
- Per-language JSON files containing:
  - \`meta\`: Language metadata (name, direction, Google Translate code)
  - \`translations\`: Key-value pairs with source English and current translation
  - \`translated\`: Boolean indicating if a translation exists

### /templates
- Import template and example format

## Translation Workflow

### Step 1: Use Google Translate as Starting Point
Each language has a Google Translate code:
- Arabic (ar) → ar
- Chinese (zh) → zh-CN
- German (de) → de
- etc.

### Step 2: Human Review Required
After machine translation, human translators must:
1. Review each translated string for accuracy
2. Ensure cultural appropriateness
3. Fix any grammatical issues
4. Verify proper punctuation and formatting

### Step 3: Import Translations
Place completed translation files in /imported directory, then run:
\`\`\`bash
node import_translations.js
\`\`\`

## Important Guidelines

1. **Preserve Key Structure**: Never modify translation keys (e.g., "common.save")
2. **Interpolation**: Keep {{count}}, {{name}} placeholders intact
3. **HTML**: Preserve any HTML tags like <strong>, <em>
4. **Plurals**: Some languages have complex pluralization (see ICU MessageFormat)
5. **RTL Languages**: Arabic (ar), Hebrew (he) require RTL support
6. **Date/Time**: Use locale-appropriate formatting
7. **Currency**: Use appropriate currency symbols

## Language List

| Code | Language | Direction | Status |
|------|----------|-----------|--------|
${Object.entries(LANGUAGE_MAP).map(([code, info]) => `| ${code} | ${info.name} | ${info.dir.toUpperCase()} | Needs Review |`).join('\n')}

## Quality Checks

Before importing, verify:
- ✓ All keys from en.json are present
- ✓ No extra keys added
- ✓ No empty values (except where intentional)
- ✓ No garbled/mixed language text
- ✓ Proper character encoding (UTF-8)

## Contact
For questions about translation standards, refer to the i18n best practices documentation.
`;

fs.writeFileSync(
  path.join(OUTPUT_DIR, 'TRANSLATION_INSTRUCTIONS.md'),
  instructions,
  'utf8'
);
console.log('Created: Translation instructions');

// Helper function
function getNestedValue(obj, path) {
  return path.split('.').reduce((o, k) => (o || {})[k], obj);
}

console.log('\n=== Translation workflow generated successfully! ===');
console.log('Output directory: ' + OUTPUT_DIR);
console.log('\nNext steps:');
console.log('1. Review /translations/to_translate/ directory');
console.log('2. Use Google Translate to fill in translations');
console.log('3. Human translators review and refine');
console.log('4. Import completed translations back to /locales');