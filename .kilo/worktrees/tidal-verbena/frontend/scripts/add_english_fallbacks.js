/**
 * English Fallback Script
 * 
 * For all empty string values in translation files, populate with English text
 * from en.json to ensure the app has readable content even for untranslated keys.
 * 
 * This ensures better UX while waiting for human translations.
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

console.log('=== Adding English Fallbacks for Empty Values ===\n');

const files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak');

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let emptyCount = 0;
  
  function fillEmpty(target, source) {
    for (const key of Object.keys(source)) {
      if (target[key] === undefined) {
        // Key doesn't exist in target - if source is object, create empty structure
        if (typeof source[key] === 'object' && source[key] !== null) {
          target[key] = {};
          fillEmpty(target[key], source[key]);
        } else {
          // Use English as fallback
          target[key] = source[key];
        }
      } else if (target[key] === '' && typeof source[key] === 'string') {
        // Empty value - fill with English
        target[key] = source[key];
        emptyCount++;
      } else if (typeof target[key] === 'object' && target[key] !== null &&
                 typeof source[key] === 'object' && source[key] !== null) {
        fillEmpty(target[key], source[key]);
      }
    }
  }
  
  fillEmpty(data, en);
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
  console.log(`${file}: Added ${emptyCount} English fallbacks`);
});

console.log('\nDone! All empty values now have English fallbacks.');