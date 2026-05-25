/**
 * Remove Extra Keys from Translation Files
 * 
 * Removes keys that exist in translation files but not in en.json
 * This ensures proper structure matching and avoids duplicates
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');

const en = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'en.json'), 'utf8'));

// Collect all keys from en.json
const enKeys = new Set();
function collectKeys(obj, prefix = '') {
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    enKeys.add(fullKey);
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      collectKeys(value, fullKey);
    }
  }
}
collectKeys(en);

console.log('=== Removing Extra Keys from Translation Files ===\n');
console.log('Total keys in en.json: ' + enKeys.size + '\n');

const files = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak');

files.forEach(file => {
  const filePath = path.join(LOCALES_DIR, file);
  const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let removedCount = 0;
  
  // Function to recursively remove extra keys
  function removeExtra(obj, prefix = '') {
    const result = {};
    
    for (const [key, value] of Object.entries(obj)) {
      const fullKey = prefix ? prefix + '.' + key : key;
      
      if (!enKeys.has(fullKey)) {
        // Key doesn't exist in en.json - skip it
        removedCount++;
        continue;
      }
      
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        result[key] = removeExtra(value, fullKey);
      } else {
        result[key] = value;
      }
    }
    
    return result;
  }
  
  const cleaned = removeExtra(data);
  fs.writeFileSync(filePath, JSON.stringify(cleaned, null, 2), 'utf8');
  
  if (removedCount > 0) {
    console.log(file + ': removed ' + removedCount + ' extra keys');
  } else {
    console.log(file + ': OK');
  }
});

console.log('\nDone! All extra keys removed.');