/**
 * Fix Translation Files Structure
 * This script ensures all translation files match the structure of en.json
 * 
 * Operations:
 * 1. Add missing top-level keys from en.json
 * 2. Remove extra keys not in en.json
 * 3. Recursively process nested objects
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

// Get canonical structure from en.json
const enFile = path.join(LOCALES_DIR, 'en.json');
const en = JSON.parse(fs.readFileSync(enFile, 'utf8'));
const enKeys = Object.keys(en).sort();

console.log('=== Translation File Structure Fixer ===\n');
console.log(`Canonical (en.json) has ${enKeys.length} top-level keys\n`);

// Get all locale files
const files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak');

function mergeStructure(target, source) {
  // source is the canonical (en.json), target is the translation file
  const result = { ...target };
  
  for (const key of Object.keys(source)) {
    if (result[key] === undefined) {
      // Key doesn't exist in target - add it
      if (typeof source[key] === 'object' && source[key] !== null) {
        // For nested objects, create empty structure with same shape
        result[key] = createEmptyStructure(source[key]);
      } else {
        // For primitive values, add empty string as placeholder
        result[key] = '';
      }
    } else if (typeof source[key] === 'object' && source[key] !== null && 
               typeof result[key] === 'object' && result[key] !== null) {
      // Both are objects - recursively merge
      result[key] = mergeStructure(result[key], source[key]);
    }
    // If key exists and is not an object, keep existing value
  }
  
  return result;
}

function createEmptyStructure(obj) {
  if (Array.isArray(obj)) {
    return [];
  }
  if (typeof obj === 'object' && obj !== null) {
    const empty = {};
    for (const key of Object.keys(obj)) {
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        empty[key] = createEmptyStructure(obj[key]);
      } else {
        empty[key] = '';
      }
    }
    return empty;
  }
  return '';
}

function removeExtraKeys(target, source) {
  const result = {};
  
  for (const key of Object.keys(target)) {
    if (source[key] === undefined) {
      // Key exists in target but not in source - skip it
      console.log(`  - Removing extra key: ${key}`);
      continue;
    }
    
    if (typeof target[key] === 'object' && target[key] !== null &&
        typeof source[key] === 'object' && source[key] !== null) {
      // Both are objects - recursively process
      result[key] = removeExtraKeys(target[key], source[key]);
    } else {
      // Keep the value
      result[key] = target[key];
    }
  }
  
  return result;
}

let totalChanges = 0;

files.forEach(file => {
  console.log(`\nProcessing: ${file}`);
  
  const filePath = path.join(LOCALES_DIR, file);
  let data;
  
  try {
    data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch (e) {
    console.log(`  ERROR: Could not parse file: ${e.message}`);
    return;
  }
  
  const originalKeys = Object.keys(data).sort();
  
  // Find missing keys (in en but not in file)
  const missingKeys = enKeys.filter(k => !originalKeys.includes(k));
  // Find extra keys (in file but not in en)
  const extraKeys = originalKeys.filter(k => !enKeys.includes(k));
  
  console.log(`  Original keys: ${originalKeys.length}`);
  console.log(`  Missing keys: ${missingKeys.length}`);
  console.log(`  Extra keys to remove: ${extraKeys.length}`);
  
  // Step 1: Remove extra keys
  let processed = removeExtraKeys(data, en);
  
  // Step 2: Add missing keys
  processed = mergeStructure(processed, en);
  
  // Write the fixed file
  fs.writeFileSync(filePath, JSON.stringify(processed, null, 2), 'utf8');
  
  const changes = missingKeys.length + extraKeys.length;
  totalChanges += changes;
  console.log(`  Fixed! ${changes} changes made.`);
});

console.log(`\n=== Total changes: ${totalChanges} ===\n`);
console.log('Done! All translation files now match en.json structure.');