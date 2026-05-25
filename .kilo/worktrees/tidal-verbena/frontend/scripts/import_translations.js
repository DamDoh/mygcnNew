/**
 * Import Translated Files Script
 * 
 * This script imports translations from human translators or
 * translation workflow output back into the locale files.
 * 
 * Usage:
 *   node import_translations.js [--lang=es]
 *   node import_translations.js --all
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const IMPORT_DIR = path.join(__dirname, '../translations/imported');
const TO_TRANSLATE_DIR = path.join(__dirname, '../translations/to_translate');

// Load English source for validation
const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

console.log('=== Import Translations ===\n');

// Check if import directory exists
if (!fs.existsSync(IMPORT_DIR)) {
  console.log('No imported translations found.');
  console.log('Place translation files in: ' + IMPORT_DIR);
  process.exit(0);
}

// Get all JSON files in import directory
const files = fs.readdirSync(IMPORT_DIR).filter(f => f.endsWith('.json'));

if (files.length === 0) {
  console.log('No translation files found in import directory.');
  process.exit(0);
}

// Process arguments
const args = process.argv.slice(2);
const langFilter = args.find(a => a.startsWith('--lang='))?.split('=')[1];
const importAll = args.includes('--all');

const filesToProcess = langFilter 
  ? files.filter(f => f.startsWith(langFilter))
  : files;

console.log(`Found ${files.length} translation file(s) to import\n`);

let successCount = 0;
let errorCount = 0;

filesToProcess.forEach(file => {
  const langCode = file.replace('.json', '');
  console.log(`Processing: ${langCode}...`);
  
  try {
    const importedData = JSON.parse(fs.readFileSync(path.join(IMPORT_DIR, file), 'utf8'));
    
    // Determine the translation data format
    let translations;
    
    // Format 1: Flat key-value pairs
    if (typeof importedData === 'object' && !importedData.translations) {
      translations = importedData;
    }
    // Format 2: With metadata and translations object
    else if (importedData.translations) {
      translations = importedData.translations;
    }
    // Format 3: From to_translate directory (with source/current)
    else {
      // Need to extract just the current translations
      translations = {};
      for (const [key, entry] of Object.entries(importedData.translations || {})) {
        if (entry.current && entry.translated) {
          translations[key] = entry.current;
        }
      }
    }
    
    // Validate against English keys
    const enKeys = new Set();
    function collectKeys(obj, prefix = '') {
      for (const [key, value] of Object.entries(obj)) {
        const fullKey = prefix ? prefix + '.' + key : key;
        enKeys.add(fullKey);
        if (typeof value === 'object' && value !== null) {
          collectKeys(value, fullKey);
        }
      }
    }
    collectKeys(en);
    
    // Check for missing or extra keys
    const importKeys = new Set(Object.keys(translations));
    const missingKeys = [...enKeys].filter(k => !importKeys.has(k));
    const extraKeys = [...importKeys].filter(k => !enKeys.has(k));
    
    if (extraKeys.length > 0) {
      console.log(`  Warning: ${extraKeys.length} extra keys will be ignored`);
      // Remove extra keys
      extraKeys.forEach(k => delete translations[k]);
    }
    
    if (missingKeys.length > 0) {
      console.log(`  Warning: ${missingKeys.length} keys are missing (will use English fallback)`);
    }
    
    // Reconstruct nested structure from flat keys
    const nested = {};
    for (const [key, value] of Object.entries(translations)) {
      setNestedValue(nested, key, value);
    }
    
    // Write to locales directory
    const outputPath = path.join(LOCALES_DIR, langCode + '.json');
    fs.writeFileSync(outputPath, JSON.stringify(nested, null, 2), 'utf8');
    
    console.log(`  ✓ Imported ${Object.keys(translations).length} translations`);
    successCount++;
    
  } catch (e) {
    console.log(`  ✗ Error: ${e.message}`);
    errorCount++;
  }
});

console.log('\n=== Summary ===');
console.log(`Successful: ${successCount}`);
console.log(`Errors: ${errorCount}`);
console.log('\nAll translations imported to: ' + LOCALES_DIR);

// Helper function
function setNestedValue(obj, path, value) {
  const parts = path.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) current[parts[i]] = {};
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}