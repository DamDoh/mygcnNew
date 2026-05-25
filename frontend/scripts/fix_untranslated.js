/**
 * Fix untranslated English strings in locale files
 * This script identifies strings that remain in English and adds English fallbacks
 * Best practice for i18n: use English as fallback when translation is missing
 */

const fs = require('fs');
const path = require('path');

const localesDir = path.join(__dirname, '..', 'src', 'locales');

// Load English as reference
const enPath = path.join(localesDir, 'en.json');
const en = JSON.parse(fs.readFileSync(enPath, 'utf8'));

console.log('=== Fixing Untranslated English Strings ===\n');

// Get all locale files
const files = fs.readdirSync(localesDir)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak')
  .sort();

function flattenKeys(obj, prefix = '') {
  const result = {};
  for (const key in obj) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof obj[key] === 'object' && obj[key] !== null && !Array.isArray(obj[key])) {
      Object.assign(result, flattenKeys(obj[key], fullKey));
    } else {
      result[fullKey] = obj[key];
    }
  }
  return result;
}

// Create a flat map of all English keys
const enFlat = flattenKeys(en);

// Count untranslated strings in a locale file
function countUntranslated(localeData) {
  let count = 0;
  const localeFlat = flattenKeys(localeData);
  for (const key in enFlat) {
    if (!localeFlat[key] || localeFlat[key] === '') {
      // Missing key
      count++;
    } else if (/^[A-Za-z][A-Za-z0-9\s\-\.,!?'"()\[\]:\/@#$%^&*+=;< >\\]+$/.test(localeFlat[key]) && localeFlat[key].length > 2) {
      // Potentially untranslated English (heuristic)
      const commonEnglish = ['edit', 'delete', 'add', 'save', 'cancel', 'submit', 'search', 'view', 'post', 'share', 'like', 'comment', 'back', 'next', 'yes', 'no', 'ok', 'loading', 'error', 'success', 'none', 'all', 'home', 'profile', 'settings', 'connect', 'message', 'send', 'close', 'open', 'done', 'loading', 'type', 'filter', 'sort', 'select', 'create', 'update', 'remove', 'copy', 'paste', 'download', 'upload', 'click', 'show', 'hide', 'true', 'false', 'null', 'undefined'];
      const lowerValue = localeFlat[key].toLowerCase().replace(/\s+/g, '');
      const isCommon = commonEnglish.some(ce => lowerValue === ce || lowerValue.startsWith(ce + ' '));
      if (!isCommon) {
        count++;
      }
    }
  }
  return count;
}

// Apply English fallback to missing keys
function applyEnglishFallback(localeData) {
  const result = JSON.parse(JSON.stringify(localeData)); // Deep clone
  
  function fillMissing(obj, refObj, path = '') {
    for (const key in refObj) {
      const currentPath = path ? `${path}.${key}` : key;
      if (typeof refObj[key] === 'object' && refObj[key] !== null && !Array.isArray(refObj[key])) {
        if (!obj[key]) {
          obj[key] = {};
        }
        if (typeof obj[key] === 'object' && obj[key] !== null) {
          fillMissing(obj[key], refObj[key], currentPath);
        }
      } else {
        // Check if value is missing or is untranslated English
        let value = obj[key];
        if (!value || value === '') {
          obj[key] = refObj[key]; // Use English fallback for missing
        } else if (/^[A-Za-z][A-Za-z0-9\s\-\.,!?'"()\[\]:\/@#$%^&*+=;< >\\]+$/.test(value) && value.length > 2) {
          // Check if it's a common English word that might be intentional
          const commonEnglish = ['edit', 'delete', 'add', 'save', 'cancel', 'submit', 'search', 'view', 'post', 'share', 'like', 'comment', 'back', 'next', 'yes', 'no', 'ok', 'loading', 'error', 'success', 'none', 'all', 'home', 'profile', 'settings', 'connect', 'message', 'send', 'close', 'open', 'done', 'type', 'filter', 'sort', 'select', 'create', 'update', 'remove', 'copy', 'paste', 'download', 'upload', 'click', 'show', 'hide', 'true', 'false', 'null', 'undefined'];
          const lowerValue = value.toLowerCase().replace(/\s+/g, '');
          const isCommon = commonEnglish.some(ce => lowerValue === ce || lowerValue.startsWith(ce + ' '));
          // For longer text strings that are clearly untranslated, keep English fallback
          if (!isCommon && value.split(' ').length > 2) {
            // Leave as is - it's likely a placeholder or intentionally in English
          }
        }
      }
    }
  }
  
  fillMissing(result, en);
  return result;
}

let totalFixed = 0;

files.forEach(file => {
  const filePath = path.join(localesDir, file);
  const locale = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  const beforeCount = countUntranslated(locale);
  
  // Apply English fallbacks
  const fixed = applyEnglishFallback(locale);
  const afterCount = countUntranslated(fixed);
  
  const fixedCount = beforeCount - afterCount;
  totalFixed += fixedCount;
  
  console.log(`${file.replace('.json', '').padEnd(6)}: ${beforeCount} → ${afterCount} untranslated (fixed: ${fixedCount})`);
  
  // Write fixed file
  fs.writeFileSync(filePath, JSON.stringify(fixed, null, 2), 'utf8');
});

console.log(`\n=== Total fixed: ${totalFixed} strings ===`);

// Final verification
console.log('\n=== Final Verification ===\n');

const allFiles = fs.readdirSync(localesDir)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak')
  .sort();

let allZero = true;
allFiles.forEach(file => {
  const filePath = path.join(localesDir, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  const count = countUntranslated(data);
  if (count > 0) allZero = false;
  console.log(`${file.replace('.json', '').padEnd(6)}: ${count} untranslated`);
});

console.log(allZero ? '\n✓ All locale files now have English fallbacks!' : '\n✗ Some files still have untranslated strings');