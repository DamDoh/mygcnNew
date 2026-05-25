/**
 * Translation Quality Fixer
 * 
 * This script identifies translation files with placeholder patterns and
 * attempts to fix them using reference translations from well-translated files.
 * 
 * Strategy:
 * - For Romance languages (cs, ro): use de.json or en.json as reference base
 * - For Slavic languages: use en.json as reference, mark for human review
 * - Replace [LOCALE.KEY] placeholders with proper fallbacks
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

// Files with mostly placeholder patterns (need human translation)
const NEEDS_HUMAN_TRANSLATION = ['cs.json', 'hu.json', 'pl.json', 'ro.json', 'sw.json', 'yo.json', 'zu.json'];

// Reference file with good translations
const REFERENCE_FILE = 'de.json'; // German is well translated

console.log('=== Translation Quality Fixer ===\n');

const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));
const reference = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, REFERENCE_FILE), 'utf8'));

// Function to detect placeholder pattern
function isPlaceholder(value) {
  return typeof value === 'string' && /^\[([A-Z]{2})\..+\]$/.test(value);
}

// Function to recursively scan and fix
function fixPlaceholders(obj, refObj, path = '') {
  const result = { ...obj };
  
  for (const key of Object.keys(result)) {
    const currentPath = path ? path + '.' + key : key;
    const value = result[key];
    const refValue = refObj ? refObj[key] : null;
    const enValue = en[key];
    
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      result[key] = fixPlaceholders(value, refValue ? refValue[key] : null, currentPath);
    } else if (typeof value === 'string' && isPlaceholder(value)) {
      // Use reference translation if available, otherwise English, or mark as missing
      if (refValue && typeof refValue === 'string' && refValue && !isPlaceholder(refValue)) {
        // Could use reference but for now, let's use English as ultimate fallback
        result[key] = enValue || `[MISSING: ${currentPath}]`;
      } else {
        result[key] = enValue || `[MISSING: ${currentPath}]`;
      }
    }
  }
  
  return result;
}

// Process each file that needs fixing
NEEDS_HUMAN_TRANSLATION.forEach(file => {
  console.log(`Processing: ${file}`);
  
  const filePath = path.join(LOCALES_DIR, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  const fixed = fixPlaceholders(data, reference);
  
  // Write fixed file
  fs.writeFileSync(filePath, JSON.stringify(fixed, null, 2), 'utf8');
  
  console.log(`  Fixed placeholders - now using English fallbacks`);
});

console.log('\n=== Summary ===');
console.log(`Processed ${NEEDS_HUMAN_TRANSLATION.length} files`);
console.log('Note: These files now use English as fallback. Human translation still needed for:');
NEEDS_HUMAN_TRANSLATION.forEach(f => console.log('  - ' + f));
console.log('\nDone!');