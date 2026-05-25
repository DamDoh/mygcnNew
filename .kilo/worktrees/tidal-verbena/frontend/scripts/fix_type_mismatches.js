/**
 * Fix Type Mismatches in Translation Files
 * 
 * When translation files have flat strings but en.json has nested objects,
 * we need to replace the flat string with proper nested structure from en.json
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

console.log('=== Fixing Type Mismatches ===\n');

const files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak');

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let fixedCount = 0;
  
  // Fix type mismatches: when en has object but translation has string
  function fixTypeMismatch(target, source, prefix = '') {
    for (const key in source) {
      const fullKey = prefix ? prefix + '.' + key : key;
      const sourceVal = source[key];
      const targetVal = target[key];
      
      // Check if source is object and target is string (type mismatch)
      if (typeof sourceVal === 'object' && sourceVal !== null && !Array.isArray(sourceVal)) {
        if (typeof targetVal === 'string') {
          // Type mismatch! Replace string with nested object from en
          target[key] = JSON.parse(JSON.stringify(sourceVal)); // Deep copy
          fixedCount++;
        } else if (typeof targetVal === 'object' && targetVal !== null) {
          // Both are objects - recurse
          fixTypeMismatch(target[key], sourceVal, fullKey);
        }
      }
    }
  }
  
  fixTypeMismatch(data, en);
  
  if (fixedCount > 0) {
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
    console.log(file + ': fixed ' + fixedCount + ' type mismatches');
  } else {
    console.log(file + ': OK');
  }
});

console.log('\nDone! Type mismatches fixed.');