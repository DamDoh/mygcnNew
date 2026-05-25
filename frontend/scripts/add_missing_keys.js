/**
 * Add Missing Keys to Translation Files
 * 
 * Adds any missing keys from en.json to translation files
 * Uses English as fallback for missing translations
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

console.log('=== Adding Missing Keys to Translation Files ===\n');

const files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak');

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let addedCount = 0;
  
  // Recursively add missing keys
  function addMissing(target, source, prefix = '') {
    for (const key in source) {
      const fullKey = prefix ? prefix + '.' + key : key;
      
      if (target[key] === undefined) {
        // Key doesn't exist - add it with English fallback
        target[key] = source[key];
        addedCount++;
      } else if (typeof source[key] === 'object' && source[key] !== null &&
                 typeof target[key] === 'object' && target[key] !== null) {
        // Both are objects - recurse
        addMissing(target[key], source[key], fullKey);
      }
    }
  }
  
  addMissing(data, en);
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
  
  if (addedCount > 0) {
    console.log(file + ': added ' + addedCount + ' missing keys');
  } else {
    console.log(file + ': OK');
  }
});

console.log('\nDone! All missing keys added with English fallbacks.');