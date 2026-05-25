#!/usr/bin/env node
/**
 * Full Auto-Translation Script
 * 
 * Translates all untranslated English strings in all language files
 * using Google Translate API, then removes [NEEDS_TRANSLATION] markers.
 * 
 * Usage:
 *   node translate_full.js              # Translate all languages
 *   node translate_full.js --lang=km     # Translate specific language
 *   node translate_full.js --dry-run    # Show what would be translated
 */

const fs = require('fs');
const path = require('path');
const https = require('https');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const enJsonPath = path.join(LOCALES_DIR, 'en.json');

// Language mapping
const LANG_MAP = {
  'ar': 'ar', 'bg': 'bg', 'cs': 'cs', 'de': 'de', 'es': 'es',
  'fil': 'fil', 'fr': 'fr', 'ha': 'ha', 'he': 'he', 'hi': 'hi',
  'hu': 'hu', 'kk': 'kk', 'km': 'km', 'ko': 'ko', 'ky': 'ky',
  'mn': 'mn', 'ms': 'ms', 'ne': 'ne', 'pl': 'pl', 'pt': 'pt',
  'ro': 'ro', 'ru': 'ru', 'sw': 'sw', 'tg': 'tg', 'th': 'th',
  'tk': 'tk', 'tr': 'tr', 'uk': 'uk', 'uz': 'uz', 'vi': 'vi',
  'yo': 'yo', 'zh': 'zh', 'zu': 'zu'
};

// Parse arguments
const args = process.argv.slice(2);
const options = {
  dryRun: args.includes('--dry-run'),
  lang: args.find(arg => arg.startsWith('--lang='))?.split('=')[1]
};

console.log('=================================================');
console.log('Full Auto-Translation using Google Translate API');
console.log('=================================================');
console.log(`Options:`, options);

// Load English source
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
console.log(`Total English strings to translate: ${Object.keys(enFlat).length}\n`);

// Translate using Google Translate API
function translate(text, targetLang) {
  return new Promise((resolve) => {
    if (!text || typeof text !== 'string' || text.length === 0) {
      resolve(text);
      return;
    }
    
    // Skip placeholders
    if (text.includes('{{') || text.includes('{') || text.includes('%') || text.includes('__')) {
      resolve(text);
      return;
    }

    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=${targetLang}&dt=t&q=${encoded}`;
    
    https.get(url, (res) => {
      let d = '';
      res.on('data', chunk => d += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(d);
          if (json && json[0] && json[0][0]) {
            resolve(json[0][0][0] || text);
          } else {
            resolve(text);
          }
        } catch (e) { 
          resolve(text); 
        }
      });
    }).on('error', () => resolve(text));
  });
}

// Set nested value in object
function setNestedValue(obj, key, value) {
  const parts = key.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) current[parts[i]] = {};
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}

// Get nested value from object
function getNestedValue(obj, key) {
  const parts = key.split('.');
  let current = obj;
  for (const part of parts) {
    if (!current || !current[part]) return undefined;
    current = current[part];
  }
  return current;
}

// Process a single language file
async function processLanguage(langCode) {
  const filePath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  if (!fs.existsSync(filePath)) {
    console.log(`  ⚠️  File not found: ${langCode}.json`);
    return { langCode, translated: 0, skipped: 0 };
  }
  
  console.log(`Processing ${langCode}...`);
  
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  // Find all untranslated strings and translate them
  let translated = 0;
  let skipped = 0;
  
  // Collect all keys that need translation
  const keysToTranslate = [];
  
  function findUntranslated(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      const fullKey = prefix ? `${prefix}.${key}` : key;
      
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        findUntranslated(value, fullKey);
      } else if (typeof value === 'string') {
        // Check if it's English (exact match with English source)
        if (enFlat[fullKey] && value === enFlat[fullKey]) {
          keysToTranslate.push(fullKey);
        }
      }
    }
  }
  
  findUntranslated(data);
  console.log(`  Found ${keysToTranslate.length} untranslated strings`);
  
  // Translate in batches
  const batchSize = 20;
  for (let i = 0; i < keysToTranslate.length; i += batchSize) {
    const batch = keysToTranslate.slice(i, i + batchSize);
    const enValues = batch.map(k => enFlat[k]);
    
    // Translate batch
    const promises = enValues.map(v => translate(v, langCode));
    const translations = await Promise.all(promises);
    
    // Apply translations
    batch.forEach((key, j) => {
      const newValue = translations[j];
      const oldValue = getNestedValue(data, key);
      
      if (newValue && newValue !== enFlat[key]) {
        setNestedValue(data, key, newValue);
        translated++;
      } else {
        skipped++;
      }
    });
    
    // Rate limit
    if (i + batchSize < keysToTranslate.length) {
      await new Promise(r => setTimeout(r, 200));
    }
    
    // Progress
    const progress = Math.min(i + batchSize, keysToTranslate.length);
    process.stdout.write(`  Progress: ${progress}/${keysToTranslate.length}\r`);
  }
  
  console.log(`  Translated: ${translated}, Skipped: ${skipped}`);
  
  // Write file
  if (!options.dryRun && translated > 0) {
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
    console.log(`  ✓ Saved ${langCode}.json`);
  }
  
  return { langCode, translated, skipped };
}

// Main execution
async function main() {
  const languages = options.lang ? [options.lang] : Object.keys(LANG_MAP);
  
  let totalTranslated = 0;
  let totalSkipped = 0;
  
  for (const lang of languages) {
    if (!LANG_MAP[lang]) {
      console.log(`Unknown language: ${lang}`);
      continue;
    }
    
    const result = await processLanguage(lang);
    totalTranslated += result.translated;
    totalSkipped += result.skipped;
  }
  
  console.log('\n=================================================');
  console.log('Summary');
  console.log('=================================================');
  console.log(`Total translated: ${totalTranslated}`);
  console.log(`Total skipped: ${totalSkipped}`);
  
  if (options.dryRun) {
    console.log('\n⚠️  This was a dry run - no files were modified');
  } else {
    console.log('\n✅ Translation complete!');
  }
}

main().catch(err => {
  console.error('Error:', err.message);
  process.exit(1);
});