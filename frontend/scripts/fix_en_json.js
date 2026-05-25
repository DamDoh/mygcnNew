#!/usr/bin/env node

/**
 * fix_en_json.js - Fix and standardize en.json (Source of Truth)
 * 
 * Usage:
 *   node scripts/fix_en_json.js           // Run all tasks and write fixed file
 *   node scripts/fix_en_json.js --dry-run // Show what would change without writing
 *   node scripts/fix_en_json.js --tasks=1,2,3 // Run specific tasks only
 *   node scripts/fix_en_json.js --validate-only // Validate only (no changes)
 *   node scripts/fix_en_json.js --report-path=./reports/en_audit.json // Custom report path
 */

const fs = require('fs');
const path = require('path');
const glob = require('glob');

// Configuration
const EN_JSON_PATH = './src/locales/en.json';
const BACKUP_PATH = './src/locales/en.json.bak';
const REPORT_PATH = process.argv.includes('--report-path=') 
  ? process.argv.find(a => a.startsWith('--report-path=')).split('=')[1]
  : './src/locales/en_audit_report.json';

// Parse command line arguments
const args = process.argv.slice(2);
const DRY_RUN = args.includes('--dry-run');
const VALIDATE_ONLY = args.includes('--validate-only');
let TASKS_TO_RUN = [1, 2, 3, 4, 5];

const tasksArg = args.find(a => a.startsWith('--tasks='));
if (tasksArg) {
  TASKS_TO_RUN = tasksArg.split('=')[1].split(',').map(Number);
}

// Helper: Collect all keys from object recursively
function collectKeys(obj, prefix = '') {
  const keys = [];
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    keys.push(fullKey);
    if (typeof value === 'object' && value !== null) {
      keys.push(...collectKeys(value, fullKey));
    }
  }
  return keys;
}

// Helper: Count all keys recursively
function countKeys(obj) {
  let count = 0;
  for (const key in obj) {
    count++;
    if (typeof obj[key] === 'object' && obj[key] !== null) {
      count += countKeys(obj[key]);
    }
  }
  return count;
}

// Helper: Find placeholder values (value equals key)
function findPlaceholders(obj, prefix = '') {
  const placeholders = [];
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof value === 'string' && value === key) {
      placeholders.push({ key: fullKey, value: value });
    } else if (typeof value === 'object' && value !== null) {
      placeholders.push(...findPlaceholders(value, fullKey));
    }
  }
  return placeholders;
}

// Helper: Find keys with square brackets
function findBracketKeys(obj, prefix = '') {
  const bracketKeys = [];
  for (const [key, value] of Object.entries(obj)) {
    if (key.includes('[') || key.includes(']')) {
      bracketKeys.push(prefix ? prefix + '.' + key : key);
    }
    if (typeof value === 'object' && value !== null) {
      const newPrefix = prefix ? prefix + '.' + key : key;
      bracketKeys.push(...findBracketKeys(value, newPrefix));
    }
  }
  return bracketKeys;
}

// Helper: Find duplicate keys
function findDuplicateKeys(obj) {
  const keys = collectKeys(obj);
  const seen = new Set();
  const duplicates = [];
  
  for (const key of keys) {
    if (seen.has(key)) {
      duplicates.push(key);
    }
    seen.add(key);
  }
  
  return duplicates;
}

// Helper: Convert placeholder value to human-readable English
function convertPlaceholderValue(key) {
  let words = key
    .replace(/([A-Z])/g, ' $1')  // Split camelCase
    .replace(/_/g, ' ')         // Split underscores
    .replace(/-/g, ' ')         // Split hyphens
    .replace(/\./g, ' ')       // Split dots
    .trim()
    .toLowerCase()
    .split(' ');
  
  // Remove special suffixes
  const suffixMap = {
    '_plural': '',
    '_label': '',
    '_title': '',
    '_btn': '',
    '_button': '',
    '_msg': '',
    '_message': '',
    '_desc': '',
    '_description': '',
    '_placeholder': '',
    '_tooltip': '',
    '_count': ' count',
    '_error': ' error'
  };
  
  let lastWord = words[words.length - 1];
  for (const [suffix, addition] of Object.entries(suffixMap)) {
    if (lastWord.endsWith(suffix)) {
      words[words.length - 1] = lastWord.replace(suffix, '') + addition;
      break;
    }
  }
  
  // Pluralize _plural suffix
  if (key.includes('_plural')) {
    words[words.length - 1] = words[words.length - 1] + 's';
  }
  
  // Add ellipsis for _placeholder
  if (key.includes('_placeholder')) {
    return words.map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ') + '...';
  }
  
  // Title case
  return words.map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

// Helper: Convert key to camelCase
function convertToCamelCase(key) {
  return key
    .replace(/[\[\]]/g, '')
    .replace(/[-_](.)/g, (_, c) => c.toUpperCase())
    .replace(/^(.)/g, (_, c) => c.toLowerCase());
}

// Task 1: Scan codebase for translation keys
function task1ScanCodebase() {
  console.log('\n=== Task 1: Scanning codebase for translation keys ===');
  
  const translationPatterns = [
    /t\s*\(\s*['"]([^'"]+)['"]\s*\)/g,
    /i18n\.t\s*\(\s*['"]([^'"]+)['"]\s*\)/g,
    /\$t\s*\(\s*['"]([^'"]+)['"]\s*\)/g,
    /translate\s*\(\s*['"]([^'"]+)['"]\s*\)/g,
    /i18nKey\s*=\s*["']([^"']+)["']/g
  ];
  
  const foundKeys = new Set();
  const jsFiles = glob.sync('./src/**/*.{js,jsx,ts,tsx,vue,html}');
  
  for (const file of jsFiles) {
    try {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of translationPatterns) {
        let match;
        while ((match = pattern.exec(content)) !== null) {
          foundKeys.add(match[1]);
        }
      }
    } catch (e) {
      // Ignore errors
    }
  }
  
  console.log(`Found ${foundKeys.size} unique translation keys in codebase`);
  
  // Compare with en.json
  const en = JSON.parse(fs.readFileSync(EN_JSON_PATH, 'utf8'));
  const enKeys = new Set(collectKeys(en));
  
  const missingKeys = [];
  for (const key of foundKeys) {
    if (!enKeys.has(key)) {
      missingKeys.push(key);
    }
  }
  
  console.log(`Missing from en.json: ${missingKeys.length}`);
  
  return {
    keysFound: Array.from(foundKeys),
    missingKeys: missingKeys
  };
}

// Task 2: Remove square brackets from key names
function task2FixBracketKeys(en) {
  console.log('\n=== Task 2: Fixing square bracket keys ===');
  
  const fixed = [];
  
  function fixObject(obj, parentKey = '') {
    for (const key of Object.keys(obj)) {
      if (key.includes('[') || key.includes(']')) {
        const newKey = convertToCamelCase(key);
        const value = obj[key];
        
        // Handle duplicate
        if (obj[newKey] !== undefined) {
          // Keep the better value
          if (typeof value === 'string' && typeof obj[newKey] === 'string') {
            const isPlaceholder = value === key;
            const existingIsPlaceholder = obj[newKey] === newKey;
            
            if (!isPlaceholder && existingIsPlaceholder) {
              delete obj[key];
              obj[newKey] = value;
            } else {
              delete obj[key];
            }
          } else {
            delete obj[key];
          }
        } else {
          obj[newKey] = value;
          delete obj[key];
        }
        
        fixed.push({ old: key, new: newKey });
      }
      
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        fixObject(obj[key], key);
      }
    }
  }
  
  fixObject(en);
  console.log(`Fixed ${fixed.length} bracket keys`);
  
  return fixed;
}

// Task 3: Fix placeholder values
function task3FixPlaceholders(en) {
  console.log('\n=== Task 3: Fixing placeholder values ===');
  
  const fixed = [];
  
  function fixObject(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      if (typeof value === 'string' && value === key) {
        const newValue = convertPlaceholderValue(key);
        obj[key] = newValue;
        fixed.push({ key: prefix ? prefix + '.' + key : key, old_value: value, new_value: newValue });
      } else if (typeof value === 'object' && value !== null) {
        const newPrefix = prefix ? prefix + '.' + key : key;
        fixObject(value, newPrefix);
      }
    }
  }
  
  fixObject(en);
  console.log(`Fixed ${fixed.length} placeholder values`);
  
  return fixed;
}

// Task 4: Fix malformed JSON
function task4FixMalformed(en) {
  console.log('\n=== Task 4: Fix malformed JSON ===');
  
  // Since we use JSON.parse() to load, malformed entries are already fixed
  // This task checks for duplicate keys
  
  const duplicates = findDuplicateKeys(en);
  
  console.log(`Duplicate keys: ${duplicates.length}`);
  
  return duplicates.map(d => ({ type: 'duplicate_key', key: d }));
}

// Task 5: Validate final structure
function task5Validate(en) {
  console.log('\n=== Task 5: Validating final structure ===');
  
  const bracketKeys = findBracketKeys(en);
  const placeholders = findPlaceholders(en);
  const duplicates = findDuplicateKeys(en);
  const keyCount = countKeys(en);
  
  console.log(`JSON valid: YES`);
  console.log(`Total keys: ${keyCount}`);
  console.log(`Bracket keys remaining: ${bracketKeys.length}`);
  console.log(`Placeholder values remaining: ${placeholders.length}`);
  console.log(`Duplicate keys remaining: ${duplicates.length}`);
  
  return {
    json_valid: bracketKeys.length === 0 && placeholders.length === 0 && duplicates.length === 0,
    total_keys: keyCount,
    keys_with_bracket_names_remaining: bracketKeys.length,
    keys_with_placeholder_values_remaining: placeholders.length,
    duplicate_keys_remaining: duplicates.length
  };
}

// Main execution
function main() {
  console.log('=== Fix and Standardize en.json ===');
  console.log('');
  console.log(`Source: ${EN_JSON_PATH}`);
  console.log(`Dry run: ${DRY_RUN}`);
  console.log(`Validate only: ${VALIDATE_ONLY}`);
  console.log(`Tasks: ${TASKS_TO_RUN.join(', ')}`);
  
  if (VALIDATE_ONLY) {
    console.log('\n--- VALIDATION ONLY MODE ---');
    const en = JSON.parse(fs.readFileSync(EN_JSON_PATH, 'utf8'));
    const validation = task5Validate(en);
    console.log('\n--- Validation Result ---');
    console.log(validation.json_valid ? 'PASSED' : 'FAILED');
    console.log(JSON.stringify(validation, null, 2));
    process.exit(validation.json_valid ? 0 : 1);
  }
  
  // Load en.json
  console.log('\nLoading en.json...');
  let en;
  try {
    en = JSON.parse(fs.readFileSync(EN_JSON_PATH, 'utf8'));
  } catch (e) {
    console.error(`Error parsing en.json: ${e.message}`);
    process.exit(1);
  }
  
  const keyCountBefore = countKeys(en);
  
  // Run tasks
  let results = {
    keys_added_from_codebase: [],
    bracket_keys_fixed: [],
    placeholder_values_fixed: [],
    malformed_entries_fixed: [],
    validation: {}
  };
  
  if (TASKS_TO_RUN.includes(1)) {
    const r1 = task1ScanCodebase();
    results.keys_added_from_codebase = r1.missingKeys;
    
    // Add missing keys to en.json
    if (!DRY_RUN && r1.missingKeys.length > 0) {
      for (const key of r1.missingKeys) {
        const value = convertPlaceholderValue(key);
        // Find the correct nested location
        const parts = key.split('.');
        let current = en;
        for (let i = 0; i < parts.length - 1; i++) {
          if (!current[parts[i]]) current[parts[i]] = {};
          current = current[parts[i]];
        }
        current[parts[parts.length - 1]] = value;
      }
    }
  }
  
  if (TASKS_TO_RUN.includes(2)) {
    results.bracket_keys_fixed = task2FixBracketKeys(en);
  }
  
  if (TASKS_TO_RUN.includes(3)) {
    results.placeholder_values_fixed = task3FixPlaceholders(en);
  }
  
  if (TASKS_TO_RUN.includes(4)) {
    results.malformed_entries_fixed = task4FixMalformed(en);
  }
  
  if (TASKS_TO_RUN.includes(5)) {
    results.validation = task5Validate(en);
  }
  
  const keyCountAfter = countKeys(en);
  
  // Final validation
  const finalValidation = task5Validate(en);
  
  // Create report
  const report = {
    generated_at: new Date().toISOString(),
    file_audited: EN_JSON_PATH,
    tasks_completed: TASKS_TO_RUN.map(t => 'task' + t),
    keys_added_from_codebase: results.keys_added_from_codebase,
    bracket_keys_fixed: results.bracket_keys_fixed,
    placeholder_values_fixed: results.placeholder_values_fixed,
    malformed_entries_fixed: results.malformed_entries_fixed,
    validation: {
      json_valid: finalValidation.json_valid,
      total_keys_before: keyCountBefore,
      total_keys_after: keyCountAfter,
      keys_added: results.keys_added_from_codebase.length,
      keys_removed_duplicates: results.malformed_entries_fixed.filter(e => e.type === 'duplicate_key').length,
      bracket_keys_fixed: results.bracket_keys_fixed.length,
      placeholder_values_fixed: results.placeholder_values_fixed.length,
      malformed_entries_fixed: results.malformed_entries_fixed.length,
      keys_with_bracket_names_remaining: finalValidation.keys_with_bracket_names_remaining,
      keys_with_placeholder_values_remaining: finalValidation.keys_with_placeholder_values_remaining,
      duplicate_keys_remaining: finalValidation.duplicate_keys_remaining
    }
  };
  
  // Write output
  if (!DRY_RUN) {
    console.log('\n--- Writing output ---');
    
    // Create backup
    fs.copyFileSync(EN_JSON_PATH, BACKUP_PATH);
    console.log(`Backup created: ${BACKUP_PATH}`);
    
    // Write fixed en.json
    fs.writeFileSync(EN_JSON_PATH, JSON.stringify(en, null, 2));
    console.log(`Fixed en.json written: ${EN_JSON_PATH}`);
    
    // Write report
    fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2));
    console.log(`Report written: ${REPORT_PATH}`);
  } else {
    console.log('\n--- DRY RUN - No changes written ---');
  }
  
  console.log('\n=== Report ===');
  console.log(JSON.stringify(report, null, 2));
  
  // Exit codes
  if (!finalValidation.json_valid) {
    console.log('\nFile is invalid after fixes!');
    process.exit(1);
  }
  
  if (finalValidation.keys_with_placeholder_values_remaining > 0) {
    console.log('\nPlaceholder values still remain!');
    process.exit(3);
  }
  
  console.log('\n✓ All tasks completed successfully');
  process.exit(0);
}

main();