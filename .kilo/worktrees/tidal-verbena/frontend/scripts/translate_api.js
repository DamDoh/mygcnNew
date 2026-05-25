#!/usr/bin/env node
/**
 * Khmer Translation via MyMemory API
 * Free translation API - no key required
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const filePath = path.join(LOCALES_DIR, 'km.json');

// Load data
const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));

// Collect all English values
let englishValues = new Set();

function collect(obj, prefix = '') {
  for (const key in obj) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof obj[key] === 'object' && obj[key] !== null) {
      collect(obj[key], fullKey);
    } else if (typeof obj[key] === 'string' && /^[A-Z]/.test(obj[key])) {
      englishValues.add(obj[key]);
    }
  }
}

collect(data);
const phrases = Array.from(englishValues);
console.log(`Found ${phrases.length} English values to translate`);

// Translate via MyMemory API
function translate(text, langPair = 'en|km') {
  return new Promise((resolve, reject) => {
    const encoded = encodeURIComponent(text);
    const url = `https://api.mymemory-translated.com/get?q=${encoded}&langpair=${langPair}`;
    
    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          resolve(json.responseData.translatedText || text);
        } catch (e) {
          resolve(text);
        }
      });
    }).on('error', reject);
  });
}

// Process in batches
async function translateAll() {
  let translated = 0;
  const dict = {};
  
  console.log('Translating...');
  
  for (let i = 0; i < phrases.length; i++) {
    const phrase = phrases[i];
    process.stdout.write(`  ${i + 1}/${phrases.length}: ${phrase.substring(0, 30)}... `);
    
    try {
      const khmer = await translate(phrase);
      dict[phrase] = khmer;
      console.log(`→ ${khmer.substring(0, 30)}...`);
      translated++;
      
      // Rate limit - wait every 10 requests
      if (i % 10 === 0) await new Promise(r => setTimeout(r, 500));
    } catch (e) {
      dict[phrase] = phrase;
      console.log('ERROR');
    }
  }
  
  console.log(`\n✅ Translated ${translated} phrases`);
  
  // Apply translations
  function apply(obj, prefix = '') {
    let count = 0;
    for (const key in obj) {
      const fullKey = prefix ? `${prefix}.${key}` : key;
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        count += apply(obj[key], fullKey);
      } else if (typeof obj[key] === 'string' && dict[obj[key]]) {
        obj[key] = dict[obj[key]];
        count++;
      }
    }
    return count;
  }
  
  const applied = apply(data);
  console.log(`✅ Applied ${applied} translations`);
  
  // Save
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
  console.log('✅ Saved km.json');
}

translateAll().catch(console.error);