#!/usr/bin/env node
/**
 * Fix [MISSING: key] placeholders in language files
 * Uses actual English values from en.json to translate
 */

const fs = require('fs');
const https = require('https');

const LANGUAGES = [
  'ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi',
  'hu', 'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt',
  'ro', 'ru', 'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi',
  'yo', 'zh', 'zu'
];

// Load English source
const enData = JSON.parse(fs.readFileSync('./src/locales/en.json', 'utf8'));

function getAllKeysWithValues(obj, prefix = '') {
  const result = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof value === 'string') {
      result[fullKey] = value;
    } else if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      Object.assign(result, getAllKeysWithValues(value, fullKey));
    }
  }
  return result;
}

const enKeys = getAllKeysWithValues(enData);
console.log(`Loaded ${Object.keys(enKeys).length} English keys`);

function translate(text, targetLang) {
  return new Promise((resolve) => {
    if (!text || typeof text !== 'string') { resolve(text); return; }
    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=${targetLang}&dt=t&q=${encoded}`;
    https.get(url, (res) => {
      let d = '';
      res.on('data', chunk => d += chunk);
      res.on('end', () => {
        try { 
          const json = JSON.parse(d);
          resolve(json[0][0][0] || text); 
        } catch (e) { resolve(text); }
      });
    }).on('error', () => resolve(text));
  });
}

function setNestedValue(obj, key, value) {
  const parts = key.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) current[parts[i]] = {};
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}

async function fixLanguage(lang) {
  const filePath = `./src/locales/${lang}.json`;
  
  // Check if file has [MISSING] entries
  const rawContent = fs.readFileSync(filePath, 'utf8');
  if (!rawContent.includes('[MISSING:')) {
    console.log(`${lang}: No [MISSING] entries`);
    return;
  }
  
  const data = JSON.parse(rawContent);
  
  // Find all [MISSING: key] patterns and get the English value
  const toTranslate = [];
  const keysToCheck = Object.keys(enKeys);
  
  for (const key of keysToCheck) {
    const parts = key.split('.');
    let current = data;
    let found = false;
    
    for (const part of parts) {
      if (current && typeof current === 'object' && current[part]) {
        current = current[part];
        found = true;
      } else {
        found = false;
        break;
      }
    }
    
    if (found && typeof current === 'string' && current.startsWith('[MISSING:')) {
      toTranslate.push({ key, english: enKeys[key] });
    }
  }
  
  console.log(`${lang}: Found ${toTranslate.length} [MISSING] entries`);
  
  if (toTranslate.length === 0) return;
  
  // Translate in batches
  const batchSize = 20;
  for (let i = 0; i < toTranslate.length; i += batchSize) {
    const batch = toTranslate.slice(i, i + batchSize);
    const englishValues = batch.map(x => x.english);
    const translations = await Promise.all(englishValues.map(v => translate(v, lang)));
    
    batch.forEach((item, j) => {
      setNestedValue(data, item.key, translations[j]);
    });
    
    if (i + batchSize < toTranslate.length) {
      await new Promise(r => setTimeout(r, 200));
    }
    
    const progress = Math.min(i + batchSize, toTranslate.length);
    process.stdout.write(`  ${progress}/${toTranslate.length}\r`);
  }
  
  console.log(`  Fixed ${toTranslate.length} entries`);
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
}

async function main() {
  console.log('=== Fixing [MISSING] placeholders with correct English values ===\n');
  
  for (const lang of LANGUAGES) {
    await fixLanguage(lang);
  }
  
  console.log('\nDone!');
}

main().catch(console.error);