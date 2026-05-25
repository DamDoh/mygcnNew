#!/usr/bin/env node
/**
 * Fix [MISSING: key] placeholders in language files
 * Translates the English keys using Google Translate API
 */

const fs = require('fs');
const https = require('https');

const langs = ['cs', 'hu', 'pl', 'ro', 'sw', 'yo', 'zu'];

function translate(text, targetLang) {
  return new Promise((resolve) => {
    if (!text || typeof text !== 'string') { resolve(text); return; }
    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=${targetLang}&dt=t&q=${encoded}`;
    https.get(url, (res) => {
      let d = '';
      res.on('data', chunk => d += chunk);
      res.on('end', () => {
        try { resolve(JSON.parse(d)[0][0][0] || text); } catch (e) { resolve(text); }
      });
    }).on('error', () => resolve(text));
  });
}

async function fixLanguage(lang) {
  const filePath = `./src/locales/${lang}.json`;
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  let count = 0;
  
  // Collect all [MISSING: key] entries
  const toTranslate = [];
  function collect(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      if (typeof value === 'object' && value !== null) {
        collect(value, prefix ? prefix + '.' + key : key);
      } else if (typeof value === 'string' && value.startsWith('[MISSING:')) {
        const match = value.match(/\[MISSING: (.+)\]/);
        if (match) {
          toTranslate.push({ key: prefix ? prefix + '.' + key : key, english: match[1], obj, k: key });
        }
      }
    }
  }
  collect(data);
  
  console.log(`${lang}: Found ${toTranslate.length} [MISSING] entries`);
  
  // Translate in batches
  const batchSize = 20;
  for (let i = 0; i < toTranslate.length; i += batchSize) {
    const batch = toTranslate.slice(i, i + batchSize);
    const englishValues = batch.map(x => x.english);
    const translations = await Promise.all(englishValues.map(v => translate(v, lang)));
    
    batch.forEach((item, j) => {
      item.obj[item.k] = translations[j];
      count++;
    });
    
    // Rate limit
    if (i + batchSize < toTranslate.length) {
      await new Promise(r => setTimeout(r, 200));
    }
    
    const progress = Math.min(i + batchSize, toTranslate.length);
    process.stdout.write(`  ${progress}/${toTranslate.length}\r`);
  }
  
  console.log(`  Fixed ${count} entries`);
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
}

async function main() {
  console.log('=== Fixing [MISSING] placeholders ===\n');
  for (const lang of langs) {
    await fixLanguage(lang);
  }
  console.log('\nDone!');
}

main();