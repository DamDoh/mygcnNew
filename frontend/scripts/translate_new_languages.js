/**
 * GCN Translation Script
 * Translates en.json into 6 new languages using Google Translate API
 */

const fs = require('fs');
const https = require('https');

const languages = [
  { code: 'bn', name: 'Bengali' },
  { code: 'id', name: 'Indonesian' },
  { code: 'it', name: 'Italian' },
  { code: 'ja', name: 'Japanese' },
  { code: 'fa', name: 'Persian' },
  { code: 'ur', name: 'Urdu' }
];

// Simple translation using Google Translate
async function translate(text, targetLang) {
  return new Promise((resolve) => {
    if (!text || typeof text !== 'string' || text.length === 0) {
      resolve(text);
      return;
    }

    const encoded = encodeURIComponent(text);
    const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=${targetLang}&dt=t&q=${encoded}`;

    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          if (json && json[0] && json[0].length > 0) {
            const translated = json[0].map(item => item[0] || '').join('');
            resolve(translated || text);
          } else {
            resolve(text);
          }
        } catch (e) {
          resolve(text);
        }
      });
    }).on('error', () => {
      resolve(text);
    });
  });
}

// Recursive translation of object
async function translateObject(obj, targetLang) {
  if (typeof obj === 'string') {
    return await translate(obj, targetLang);
  }
  
  if (typeof obj !== 'object' || obj === null) {
    return obj;
  }

  const result = {};
  const keys = Object.keys(obj);
  
  for (const key of keys) {
    result[key] = await translateObject(obj[key], targetLang);
    
    // Rate limiting - 50ms between each API call
    await new Promise(r => setTimeout(r, 50));
  }
  
  return result;
}

// Count total string values to translate
function countStrings(obj) {
  let count = 0;
  function recurse(o) {
    for (const k in o) {
      if (typeof o[k] === 'string') {
        count++;
      } else if (typeof o[k] === 'object' && o[k] !== null) {
        recurse(o[k]);
      }
    }
  }
  recurse(obj);
  return count;
}

// Main
async function main() {
  console.log('=== GCN Translation to 6 New Languages ===\n');
  
  // Load English source
  const en = JSON.parse(fs.readFileSync('./src/locales/en.json', 'utf8'));
  const totalStrings = countStrings(en);
  
  console.log(`Source: en.json (${totalStrings} strings to translate)\n`);
  
  // Process each language
  for (const lang of languages) {
    console.log(`Translating to ${lang.name} (${lang.code})...`);
    const startTime = Date.now();
    
    try {
      const translated = await translateObject(en, lang.code);
      
      // Write translated file
      fs.writeFileSync(`./src/locales/${lang.code}.json`, JSON.stringify(translated, null, 2));
      
      const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
      console.log(`  ✓ Completed in ${elapsed} seconds\n`);
    } catch (e) {
      console.log(`  ✗ Failed: ${e.message}\n`);
    }
  }
  
  console.log('=== Translation Complete ===');
}

main().catch(console.error);