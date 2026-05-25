#!/usr/bin/env node

/**
 * GCN Translation Audit & Correct Script
 * 
 * Performs all 5 checks against en.json (source of truth):
 * 1. Missing Keys - Add with [NEEDS_TRANSLATION]
 * 2. Orphaned Keys - Remove from target files
 * 3. Untranslated Values - Flag identical English values
 * 4. Structural Integrity - Ensure nested structure matches en.json  
 * 5. Placeholder Consistency - Check for missing placeholders
 * 
 * Usage:
 *   node scripts/audit_translations.js [--dry-run] [--lang=code] [--report-only]
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const EN_JSON_PATH = path.join(LOCALES_DIR, 'en.json');
const REPORT_PATH = path.join(__dirname, '../../translation_audit_report.json');

// Keys to skip translation check (intentionally language-neutral)
const SKIP_TRANSLATION_KEYS = [
  'app_name',
  'brand_name', 
  'support_email',
  'website_url',
  'version',
  'copyright',
  'gcn_tagline_brand'
];

// Parse command line arguments
const args = process.argv.slice(2);
const options = {
  dryRun: args.includes('--dry-run'),
  reportOnly: args.includes('--report-only'),
  languages: null
};

// Parse --lang parameter
for (const arg of args) {
  if (arg.startsWith('--lang=')) {
    options.languages = arg.split('=')[1].split(',');
  }
}

console.log('========================================');
console.log('GCN Translation Audit & Correction Script');
console.log('========================================\n');

// ============================================
// HELPER FUNCTIONS
// ============================================

/**
 * Load en.json as source of truth
 */
function loadEnJson() {
  try {
    return JSON.parse(fs.readFileSync(EN_JSON_PATH, 'utf8'));
  } catch (error) {
    console.error('Error loading en.json:', error.message);
    process.exit(1);
  }
}

/**
 * Recursively get all flattened keys from a nested object
 * @param {Object} obj - The object to flatten
 * @param {string} prefix - Key prefix for nested keys
 * @returns {string[]} Array of dot-notation keys
 */
function getAllKeys(obj, prefix = '') {
  let keys = [];
  for (const key in obj) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof obj[key] === 'object' && obj[key] !== null && !Array.isArray(obj[key])) {
      keys = keys.concat(getAllKeys(obj[key], fullKey));
    } else {
      keys.push(fullKey);
    }
  }
  return keys;
}

/**
 * Flatten a nested object to dot-notation key-value pairs
 */
function flattenObject(obj, prefix = '') {
  const result = {};
  for (const key in obj) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof obj[key] === 'object' && obj[key] !== null && !Array.isArray(obj[key])) {
      Object.assign(result, flattenObject(obj[key], fullKey));
    } else {
      result[fullKey] = obj[key];
    }
  }
  return result;
}

/**
 * Set a nested value in an object using dot notation
 */
function setNestedValue(obj, key, value) {
  const parts = key.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) {
      current[parts[i]] = {};
    }
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}

/**
 * Delete a nested value from an object using dot notation
 */
function deleteNestedValue(obj, key) {
  const parts = key.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) {
      return; // Path doesn't exist
    }
    current = current[parts[i]];
  }
  delete current[parts[parts.length - 1]];
}

/**
 * Check if a key should be skipped from translation check
 */
function shouldSkipTranslation(key, value, enValue) {
  if (SKIP_TRANSLATION_KEYS.includes(key)) return true;
  if (typeof value !== 'string' || typeof enValue !== 'string') return false;
  // Skip URLs
  if (value.startsWith('http://') || value.startsWith('https://')) return true;
  // Skip email addresses
  if (value.includes('@') && value.includes('.')) return true;
  // Skip numeric values
  if (/^\d+$/.test(value)) return true;
  // Skip short capitalized words that are brand names
  if (value.length <= 10 && /^[A-Z][a-z]+$/.test(value) && enValue === value) return true;
  return false;
}

/**
 * Extract placeholders from a string
 * Matches: {{variable}}, {count}, %s/%d/%f, __UPPER__
 */
function extractPlaceholders(value) {
  if (typeof value !== 'string') return [];
  const placeholderRegex = /\{\{[^}]+\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}|%[sdfo]|__[A-Z_]+__/g;
  return value.match(placeholderRegex) || [];
}

/**
 * Check for placeholder mismatches between English and target
 */
function checkPlaceholders(enValue, targetValue) {
  if (typeof enValue !== 'string' || typeof targetValue !== 'string') return null;
  
  const enPlaceholders = extractPlaceholders(enValue);
  
  // If English has no placeholders, no mismatch possible
  if (enPlaceholders.length === 0) return null;
  
  const targetPlaceholders = extractPlaceholders(targetValue);
  const missing = enPlaceholders.filter(p => !targetPlaceholders.includes(p));
  
  if (missing.length > 0) return `missing ${missing.join(', ')}`;
  return null;
}

/**
 * Clean existing flags from a translation value
 */
function cleanValue(value) {
  if (typeof value !== 'string') return value;
  return value.replace(/\s*\[(NEEDS_TRANSLATION|PLACEHOLDER_MISMATCH:[^\]]+)\]/g, '').trim();
}

/**
 * Check if value already has a flag
 */
function hasFlag(value, flag) {
  if (typeof value !== 'string') return false;
  return value.includes(`[${flag}]`);
}

// ============================================
// MAIN AUDIT FUNCTION
// ============================================

/**
 * Audit and fix a single language file
 */
function auditAndFixLanguage(langCode, enData) {
  const langPath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  // Check if file exists
  if (!fs.existsSync(langPath)) {
    return { exists: false, error: 'File not found' };
  }
  
  // Parse target language file
  let targetData;
  try {
    targetData = JSON.parse(fs.readFileSync(langPath, 'utf8'));
  } catch (e) {
    return { exists: true, error: `JSON parse error: ${e.message}` };
  }
  
  // Flatten both objects for comparison
  const enFlat = flattenObject(enData);
  const targetFlat = flattenObject(targetData);
  
  const enKeys = Object.keys(enFlat);
  const targetKeys = Object.keys(targetFlat);
  const enKeySet = new Set(enKeys);
  const targetKeySet = new Set(targetKeys);
  
  // CHECK 1: Missing Keys (exist in en.json but not in target)
  const missingKeys = enKeys.filter(k => !targetKeySet.has(k));
  
  // CHECK 2: Orphaned Keys (exist in target but not in en.json)
  const orphanedKeys = targetKeys.filter(k => !enKeySet.has(k));
  
  // Collections for issues
  const untranslatedValues = [];
  const placeholderMismatches = [];
  
  // Create a deep copy to modify
  const fixedData = JSON.parse(JSON.stringify(targetData));
  
  // CHECK 1: Add missing keys with [NEEDS_TRANSLATION]
  for (const key of missingKeys) {
    setNestedValue(fixedData, key, enFlat[key] + ' [NEEDS_TRANSLATION]');
  }
  
  // CHECK 2: Remove orphaned keys
  for (const key of orphanedKeys) {
    deleteNestedValue(fixedData, key);
  }
  
  // CHECK 3 & 5: Check untranslated values and placeholders
  for (const key of enKeys) {
    const enValue = enFlat[key];
    const targetValue = targetFlat[key];
    
    if (targetValue !== undefined) {
      // Clean any existing flags for accurate detection
      const cleanTarget = cleanValue(targetValue);
      
      // Check if value is identical to English (untranslated)
      if (enValue === cleanTarget && !shouldSkipTranslation(key, cleanTarget, enValue)) {
        if (!hasFlag(targetValue, 'NEEDS_TRANSLATION')) {
          untranslatedValues.push(key);
          setNestedValue(fixedData, key, cleanTarget + ' [NEEDS_TRANSLATION]');
        }
      } 
      // Check placeholder mismatch (but only if not already flagged as untranslated)
      else if (!hasFlag(targetValue, 'NEEDS_TRANSLATION')) {
        const placeholderIssue = checkPlaceholders(enValue, cleanTarget);
        if (placeholderIssue) {
          placeholderMismatches.push({ key, issue: placeholderIssue });
          if (!hasFlag(targetValue, 'PLACEHOLDER_MISMATCH')) {
            setNestedValue(fixedData, key, cleanTarget + ` [PLACEHOLDER_MISMATCH: ${placeholderIssue}]`);
          }
        }
      }
    }
  }
  
  // Write fixed data to file (unless dry-run or report-only)
  if (!options.dryRun && !options.reportOnly) {
    const formatted = JSON.stringify(fixedData, null, 2);
    fs.writeFileSync(langPath, formatted, 'utf8');
  }
  
  // Calculate statistics
  const totalEnKeys = enKeys.length;
  const fixedKeyCount = Object.keys(flattenObject(fixedData)).length;
  
  const missingCount = missingKeys.length;
  const untranslatedCount = untranslatedValues.length;
  const orphanedCount = orphanedKeys.length;
  const placeholderCount = placeholderMismatches.length;
  
  // Determine status
  let status = 'complete';
  if (missingCount > 0 || untranslatedCount > 0 || placeholderCount > 0) {
    status = 'needs_attention';
  }
  // Critical if more than 20% missing or untranslated
  if (missingCount > totalEnKeys * 0.2 || untranslatedCount > totalEnKeys * 0.2) {
    status = 'critical';
  }
  
  return {
    exists: true,
    total_keys: fixedKeyCount,
    total_en_keys: totalEnKeys,
    missing_keys: missingKeys,
    orphaned_keys: orphanedKeys,
    untranslated_values: untranslatedValues,
    placeholder_mismatches: placeholderMismatches,
    status: status
  };
}

// ============================================
// MAIN EXECUTION
// ============================================

function main() {
  console.log(`Source of truth: en.json`);
  console.log(`Mode: ${options.dryRun ? 'DRY RUN' : options.reportOnly ? 'REPORT ONLY' : 'APPLYING FIXES'}\n`);
  
  // Load source of truth
  const enData = loadEnJson();
  const enKeys = getAllKeys(enData);
  console.log(`Total keys in en.json: ${enKeys.length}`);
  
  // Get list of language files to process
  let files = fs.readdirSync(LOCALES_DIR).filter(f => f.endsWith('.json') && f !== 'en.json');
  
  // Filter by language if specified
  if (options.languages) {
    files = files.filter(f => options.languages.includes(f.replace('.json', '')));
  }
  
  const languagesToProcess = files.map(f => f.replace('.json', ''));
  console.log(`Languages to process: ${languagesToProcess.length}\n`);
  
  // Process each language
  const results = {};
  const summary = [];
  
  for (const langCode of languagesToProcess) {
    process.stdout.write(`Processing ${langCode}...`);
    
    const result = auditAndFixLanguage(langCode, enData);
    results[langCode] = result;
    
    if (result.exists) {
      summary.push({
        code: langCode,
        total: result.total_keys || 0,
        missing: result.missing_keys?.length || 0,
        orphaned: result.orphaned_keys?.length || 0,
        untranslated: result.untranslated_values?.length || 0,
        placeholders: result.placeholder_mismatches?.length || 0,
        status: result.status
      });
      
      console.log(` ${result.missing_keys?.length || 0} missing, ${result.orphaned_keys?.length || 0} orphaned, ${result.untranslated_values?.length || 0} untranslated, ${result.placeholder_mismatches?.length || 0} placeholder - ${result.status}`);
    } else {
      console.log(` ERROR: ${result.error}`);
    }
  }
  
  // Generate audit report
  const report = {
    generated_at: new Date().toISOString(),
    source_of_truth: 'en.json',
    total_keys_in_en: enKeys.length,
    languages_audited: languagesToProcess.length,
    fix_mode: options.dryRun ? 'dry_run' : options.reportOnly ? 'report_only' : 'apply_fixes',
    summary: results
  };
  
  // Write report to file
  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2));
  console.log(`\n✓ Audit report saved to ${REPORT_PATH}`);
  
  // Print summary table
  console.log('\n========================================');
  console.log('Summary Table');
  console.log('========================================\n');
  console.log('Language | Total | Missing | Orphaned | Untranslated | Placeholders | Status');
  console.log('---------|-------|---------|---------|------------|------------|---------');
  
  for (const s of summary) {
    console.log(`${String(s.code).padEnd(8)} | ${String(s.total).padStart(5)} | ${String(s.missing).padStart(7)} | ${String(s.orphaned).padStart(8)} | ${String(s.untranslated).padStart(10)} | ${String(s.placeholders).padStart(10)} | ${s.status}`);
  }
  
  // Calculate totals by status
  const statusCounts = { complete: 0, needs_attention: 0, critical: 0 };
  for (const s of summary) {
    statusCounts[s.status]++;
  }
  
  console.log('\n========================================');
  console.log(`Totals: ${statusCounts.complete} complete, ${statusCounts.needs_attention} needs attention, ${statusCounts.critical} critical`);
  console.log('========================================');
  
  // Exit with code 1 if critical issues remain
  if (statusCounts.critical > 0) {
    console.log('\n⚠️  Critical issues found!');
    process.exit(1);
  }
  
  console.log('\n✓ Translation audit completed successfully!');
}

// Run the main function
main();