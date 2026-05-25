#!/usr/bin/env node
/**
 * Universal Translation Script
 * Translates all language files using Google Translate API
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const enPath = path.join(LOCALES_DIR, 'en.json');

// Load en.json to get language names
const enData = JSON.parse(fs.readFileSync(enPath, 'utf8'));

// Language mapping
const langMap = {
  'ar': 'ar', 'bg': 'bg', 'cs': 'cs', 'de': 'de', 'es': 'es',
  'fil': 'fil', 'fr': 'fr', 'ha': 'ha', 'he': 'he', 'hi': 'hi',
  'hu': 'hu', 'kk': 'kk', 'km': 'km', 'ko': 'ko', 'ky': 'ky',
  'mn': 'mn', 'ms': 'ms', 'ne': 'ne', 'pl': 'pl', 'pt': 'pt',
  'ro': 'ro', 'ru': 'ru', 'sw': 'sw', 'tg': 'tg', 'th': 'th',
  'tk': 'tk', 'tr': 'tr', 'uk': 'uk', 'uz': 'uz', 'vi': 'vi',
  'yo': 'yo', 'zh': 'zh', 'zu': 'zu'
};

function translate(text, targetLang) {
  return new Promise((resolve) => {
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

async function translateFile(langCode) {
  const filePath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  if (!fs.existsSync(filePath)) {
    console.log(`  ⚠️  File not found: ${langCode}.json`);
    return;
  }
  
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  // Collect English values
  let englishValues = new Set();
  function collect(obj) {
    for (const key in obj) {
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        collect(obj[key]);
      } else if (typeof obj[key] === 'string' && /^[A-Z]/.test(obj[key])) {
        englishValues.add(obj[key]);
      }
    }
  }
  collect(data);
  const phrases = Array.from(englishValues);
  
  if (phrases.length === 0) {
    console.log(`  ✅ ${langCode}.json: No English values to translate`);
    return;
  }
  
  console.log(`  Translating ${phrases.length} values to ${langCode}...`);
  
  const dict = {};
  const batchSize = 10;
  
  for (let i = 0; i < phrases.length; i += batchSize) {
    const batch = phrases.slice(i, i + batchSize);
    const results = await Promise.all(batch.map(p => translate(p, langCode)));
    
    batch.forEach((phrase, j) => {
      dict[phrase] = results[j];
    });
    
    await new Promise(r => setTimeout(r, 300));
  }
  
  // Apply translations
  function apply(obj) {
    let count = 0;
    for (const key in obj) {
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        count += apply(obj[key]);
      } else if (typeof obj[key] === 'string' && dict[obj[key]]) {
        obj[key] = dict[obj[key]];
        count++;
      }
    }
    return count;
  }
  
  const applied = apply(data);
  console.log(`  ✅ ${langCode}.json: Translated ${applied} values`);
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
}

async function main() {
  console.log('🌐 Translating all language files...\n');
  
  const targetLang = process.argv.find(arg => arg.startsWith('--lang='))?.split('=')[1];
  const languages = targetLang ? [targetLang] : Object.keys(langMap);
  
  for (const lang of languages) {
    if (lang === 'en') continue;
    console.log(`Processing ${lang}:`);
    await translateFile(lang);
  }
  
  console.log('\n✅ All translations complete!');
}

main().catch(console.error);