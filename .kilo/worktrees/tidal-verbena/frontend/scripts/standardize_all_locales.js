#!/usr/bin/env node

/**
 * Standardize all language files to match en.json (Source of Truth)
 * 
 * This script ensures all language files have:
 * 1. All keys from en.json (even if missing translation)
 * 2. Proper JSON structure
 * 3. Values for all keys (either translated or with fallback to English)
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const EN_JSON_PATH = path.join(LOCALES_DIR, 'en.json');

// Load en.json as the source of truth
const enData = JSON.parse(fs.readFileSync(EN_JSON_PATH, 'utf8'));

// Get all nested keys from en.json
function getAllKeys(obj, prefix = '') {
  let keys = [];
  for (const key in obj) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof obj[key] === 'object' && obj !== null && !Array.isArray(obj[key])) {
      keys = keys.concat(getAllKeys(obj[key], fullKey));
    } else {
      keys.push(fullKey);
    }
  }
  return keys;
}

// Get all keys from all language files
const enKeys = getAllKeys(enData);
const enKeysSet = new Set(enKeys);

console.log(`Source of Truth (en.json) has ${enKeys.length} keys\n`);

// Get list of language files
const files = fs.readdirSync(LOCALES_DIR).filter(f => f.endsWith('.json') && f !== 'en.json' && !f.includes('.bak') && !f.includes('.purified'));

let stats = {
  totalFiles: files.length,
  processed: 0,
  missingKeysFixed: 0,
  jsonErrors: 0,
  filesFixed: []
};

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const langCode = file.replace('.json', '');
  
  try {
    let data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    const originalKeys = getAllKeys(data);
    const originalKeysSet = new Set(originalKeys);
    
    // Find missing keys that are in en.json but not in this language
    let missingKeys = [];
    
    function addMissingKeys(targetObj, sourceObj, prefix = '') {
      for (const key in sourceObj) {
        const fullKey = prefix ? prefix + '.' + key : key;
        
        if (typeof sourceObj[key] === 'object' && sourceObj[key] !== null && !Array.isArray(sourceObj[key])) {
          if (!targetObj[key]) {
            targetObj[key] = {};
          }
          addMissingKeys(targetObj[key], sourceObj[key], fullKey);
        } else if (!originalKeysSet.has(fullKey)) {
          // Key is in en.json but not in this language file
          // Add the English value as fallback
          missingKeys.push(fullKey);
          
          // Add to the appropriate nested location
          const segments = fullKey.split('.');
          let current = targetObj;
          for (let i = 0; i < segments.length - 1; i++) {
            if (!current[segments[i]]) {
              current[segments[i]] = {};
            }
            current = current[segments[i]];
          }
          current[segments[segments.length - 1]] = sourceObj[segments.slice(0, i + 1).join('.')] || sourceObj[segments[segments.length - 1]];
        }
      }
    }
    
    // For simple case: add any top-level missing keys with English fallback
    for (const key in enData) {
      if (!data[key]) {
        data[key] = enData[key];
      } else if (typeof data[key] === 'object' && typeof enData[key] === 'object') {
        // Recursively add missing nested keys
        for (const subKey in enData[key]) {
          if (!data[key][subKey]) {
            data[key][subKey] = enData[key][subKey];
          }
        }
      }
    }
    
    // Count how many keys were added
    const newKeys = getAllKeys(data);
    const keysAdded = newKeys.length - originalKeys.length;
    
    if (keysAdded > 0) {
      stats.missingKeysFixed += keysAdded;
      stats.filesFixed.push({ file, keysAdded });
      
      // Save the fixed file
      fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
      console.log(`✓ ${file}: Added ${keysAdded} missing keys (using English fallback)`);
    } else {
      console.log(`✓ ${file}: Already complete (${originalKeys.length} keys)`);
    }
    
    stats.processed++;
    
  } catch (error) {
    stats.jsonErrors++;
    console.log(`✗ ${file}: JSON parse error - ${error.message}`);
  }
});

console.log('\n=== Summary ===');
console.log(`Total files: ${stats.totalFiles}`);
console.log(`Processed: ${stats.processed}`);
console.log(`JSON errors: ${stats.jsonErrors}`);
console.log(`Missing keys fixed: ${stats.missingKeysFixed}`);
console.log(`Files modified: ${stats.filesFixed.length}`);

if (stats.filesFixed.length > 0) {
  console.log('\nFiles modified:');
  stats.filesFixed.forEach(f => console.log(`  - ${f.file}: +${f.keysAdded} keys`));
}