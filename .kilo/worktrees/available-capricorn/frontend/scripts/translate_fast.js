#!/usr/bin/env node
/**
 * Fast Khmer Translation via Google Translate API
 * Processes in parallel batches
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

// Parallel translation
function translate(text) {
  return new Promise((resolve) => {
    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=km&dt=t&q=${encoded}`;
    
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

async function main() {
  const dict = {};
  const batchSize = 10;
  
  console.log('Translating...\n');
  
  for (let i = 0; i < phrases.length; i += batchSize) {
    const batch = phrases.slice(i, i + batchSize);
    const results = await Promise.all(batch.map(p => translate(p)));
    
    batch.forEach((phrase, j) => {
      dict[phrase] = results[j];
      console.log(`${i + j + 1}: ${phrase.substring(0, 25)} → ${results[j].substring(0, 25)}`);
    });
    
    // Small delay between batches
    await new Promise(r => setTimeout(r, 200));
    
    // Progress
    if ((i + batchSize) % 50 === 0) console.log(`\nProgress: ${i + batchSize}/${phrases.length}\n`);
  }
  
  console.log('\nApplying translations...');
  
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
  console.log(`Applied ${applied} translations`);
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
  console.log('✅ Saved km.json');
}

main().catch(e => { console.error(e); process.exit(1); });