#!/usr/bin/env node
/**
 * Remove NEEDS_TRANSLATION markers
 * 
 * Removes the [NEEDS_TRANSLATION] suffix from all values in language files.
 * The English text remains - human translators will fix it.
 * 
 * Usage:
 *   node remove_translation_markers.js           # Remove from all
 *   node remove_translation_markers.js --lang=km # Remove from specific
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

// Parse args
const args = process.argv.slice(2);
const targetLang = args.find(arg => arg.startsWith('--lang='))?.split('=')[1];

console.log('🧹 Removing [NEEDS_TRANSLATION] markers...\n');

// Get files to process
let files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && !f.includes('.bak') && !f.includes('.purified') && f !== 'en_audit_report.json' && f !== 'translation_audit_report.json');

if (targetLang) {
  files = files.filter(f => f.startsWith(targetLang));
}

let totalFixed = 0;

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const content = fs.readFileSync(filePath, 'utf8');
  const data = JSON.parse(content);
  
  let fixed = 0;
  
  function processObject(obj) {
    for (const key of Object.keys(obj)) {
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        processObject(obj[key]);
      } else if (typeof obj[key] === 'string' && obj[key].includes('[NEEDS_TRANSLATION]')) {
        obj[key] = obj[key].replace(/\s*\[NEEDS_TRANSLATION\]/g, '');
        fixed++;
      }
    }
  }
  
  processObject(data);
  
  if (fixed > 0) {
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
    console.log(`✅ ${file}: removed ${fixed} markers`);
    totalFixed += fixed;
  } else {
    console.log(`⏭️  ${file}: no markers found`);
  }
});

console.log(`\n📊 Total markers removed: ${totalFixed}`);
console.log('✅ Done!');