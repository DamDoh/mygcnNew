#!/usr/bin/env node
/**
 * Khmer Translation via Google Translate API
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const filePath = path.join(LOCALES_DIR, 'km.json');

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
console.log(`Found ${phrases.length} English values to translate`);

// Google Translate function
function translate(text) {
  return new Promise((resolve) => {
    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=km&dt=t&q=${encoded}`;
    
    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          const translated = json[0][0][0];
          resolve(translated || text);
        } catch (e) {
          resolve(text);
        }
      });
    }).on('error', () => resolve(text));
  });
}

// Translate all
async function run() {
  const dict = {};
  
  console.log('Translating to Khmer...\n');
  
  for (let i = 0; i < phrases.length; i++) {
    const phrase = phrases[i];
    process.stdout.write(`${i + 1}/${phrases.length}: ${phrase.substring(0, 35)}... `);
    
    const khmer = await translate(phrase);
    dict[phrase] = khmer;
    console.log(khmer.substring(0, 35));
    
    // Rate limit
    if (i % 15 === 0) await new Promise(r => setTimeout(r, 300));
  }
  
  console.log('\n✅ Translation complete, applying...');
  
  // Apply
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
  console.log(`✅ Applied ${applied} translations`);
  
  // Save
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
  console.log('✅ Saved km.json');
}

run().catch(console.error);