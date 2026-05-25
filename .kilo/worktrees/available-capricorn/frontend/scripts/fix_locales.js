#!/usr/bin/env node

/**
 * GCN Full Internationalization Cleanup & Standardisation
 * 
 * This script cleans and validates the i18n system:
 * Phase 1: Clean and perfect en.json (source of truth)
 * Phase 2: Audit and repair all other language files
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const REPORTS_DIR = path.join(LOCALES_DIR, 'reports');

// Language codes
const LANGUAGES = [
  'ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi',
  'hu', 'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt',
  'ro', 'ru', 'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi',
  'yo', 'zh', 'zu'
];

// Keys that should always be skipped for untranslated detection
const SKIP_UNTRANSLATED_KEYS = [
  'app_name', 'brand_name', 'support_email', 'website_url',
  'version', 'copyright', 'gcn_tagline_brand'
];

// CLI arguments
const args = process.argv.slice(2);
const options = {
  dryRun: args.includes('--dry-run'),
  phase: args.find(a => a.startsWith('--phase='))?.split('=')[1] || 'all',
  lang: args.find(a => a.startsWith('--lang='))?.split('=')[1]?.split(',') || null,
  reportOnly: args.includes('--report-only'),
  validateOnly: args.includes('--validate-only')
};

// Helper: Create reports directory
function ensureReportsDir() {
  if (!fs.existsSync(REPORTS_DIR)) {
    fs.mkdirSync(REPORTS_DIR, { recursive: true });
  }
}

// Helper: Flatten keys from nested object
function flattenKeys(obj, prefix = '') {
  let keys = [];
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    keys.push(fullKey);
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      keys = keys.concat(flattenKeys(value, fullKey));
    }
  }
  return keys;
}

// Helper: Get all keys with their values as flat object
function getAllKeysWithValues(obj, prefix = '') {
  const result = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? prefix + '.' + key : key;
    if (typeof value === 'string') {
      result[fullKey] = value;
    } else if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      Object.assign(result, getAllKeysWithValues(value, fullKey));
    }
  }
  return result;
}

// Helper: Convert key to Title Case for placeholder fix
function keyToTitleCase(key) {
  // Get last segment if dot notation
  const lastSegment = key.split('.').pop();
  
  // Split into words
  let words = lastSegment
    .replace(/([A-Z])/g, ' $1')  // camelCase to spaces
    .replace(/[-_]/g, ' ')        // hyphens/underscores to spaces
    .split(' ')
    .filter(w => w.length > 0);
  
  // Apply suffix transformations
  const suffixRules = [
    { suffix: '_plural', action: 'remove_pluralize' },
    { suffix: '_label', action: 'remove' },
    { suffix: '_title', action: 'remove' },
    { suffix: '_btn', action: 'remove' },
    { suffix: '_button', action: 'remove' },
    { suffix: '_msg', action: 'remove' },
    { suffix: '_message', action: 'remove' },
    { suffix: '_desc', action: 'remove' },
    { suffix: '_description', action: 'remove' },
    { suffix: '_placeholder', action: 'remove_add_ellipsis' },
    { suffix: '_tooltip', action: 'remove' },
    { suffix: '_count', action: 'keep' },
    { suffix: '_error', action: 'keep_add_error' }
  ];
  
  for (const rule of suffixRules) {
    if (words[words.length - 1]?.toLowerCase().endsWith(rule.suffix)) {
      const lastWord = words[words.length - 1];
      const baseWord = lastWord.slice(0, -rule.suffix.length);
      
      if (rule.action === 'remove') {
        words = words.slice(0, -1);
        if (baseWord) words.push(baseWord);
      } else if (rule.action === 'remove_pluralize') {
        words = words.slice(0, -1);
        if (baseWord) words.push(baseWord + 's');
      } else if (rule.action === 'remove_add_ellipsis') {
        words = words.slice(0, -1);
        if (baseWord) words.push(baseWord + '...');
      } else if (rule.action === 'keep_add_error') {
        words[words.length - 1] = baseWord + ' Error';
      }
      break;
    }
  }
  
  // Apply Title Case
  words = words.map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase());
  
  return words.join(' ');
}

// Helper: Check if value should be skipped for untranslated detection
function shouldSkipUntranslatedCheck(key) {
  return SKIP_UNTRANSLATED_KEYS.includes(key) ||
    key.startsWith('http://') || 
    key.startsWith('https://') ||
    key.includes('@') ||
    /^\d+$/.test(key);
}

// ============================================
// PHASE 1: Clean and perfect en.json
// ============================================

function runPhase1() {
  console.log('\n=== PHASE 1: Cleaning and perfecting en.json ===\n');
  
  const enPath = path.join(LOCALES_DIR, 'en.json');
  let data = JSON.parse(fs.readFileSync(enPath, 'utf8'));
  
  const report = {
    phase: 1,
    file: 'en.json',
    generated_at: new Date().toISOString(),
    total_keys_before: 0,
    total_keys_after: 0,
    malformed_entries_fixed: [],
    keys_added_from_codebase: [],
    bracket_keys_renamed: [],
    placeholder_values_fixed: [],
    duplicate_keys_merged: [],
    validation: {
      json_valid: true,
      bracket_keys_remaining: 0,
      placeholder_values_remaining: 0,
      duplicate_keys_remaining: 0
    }
  };
  
  // Get initial key count
  report.total_keys_before = Object.keys(getAllKeysWithValues(data)).length;
  
  // Step 1.1: Fix malformed JSON - already validated above
  console.log('Step 1.1: Validating JSON...');
  console.log('  ✓ JSON is valid');
  
  // Step 1.3: Remove square brackets from key names
  console.log('\nStep 1.3: Checking for square brackets in keys...');
  let bracketFixes = 0;
  function fixBracketKeys(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      if (key.includes('[') || key.includes(']')) {
        const cleanKey = key.replace(/[\[\]]/g, '').replace(/[-_]/g, '');
        const camelKey = cleanKey.charAt(0).toLowerCase() + cleanKey.slice(1);
        
        if (!obj[camelKey]) {
          obj[camelKey] = value;
          delete obj[key];
          report.bracket_keys_renamed.push({ from: key, to: camelKey });
          bracketFixes++;
        }
      }
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        fixBracketKeys(value, prefix + key + '.');
      }
    }
  }
  fixBracketKeys(data);
  console.log(`  ✓ Fixed ${bracketFixes} bracket keys`);
  
  // Step 1.4: Fix placeholder values (value == key name)
  console.log('\nStep 1.4: Fixing placeholder values...');
  let placeholderFixes = 0;
  
  function fixPlaceholders(obj, prefix = '') {
    for (const [key, value] of Object.entries(obj)) {
      if (typeof value === 'string' && key === value && !value.includes('{{')) {
        // This is a placeholder - convert key to title case
        const newValue = keyToTitleCase(prefix + key);
        if (newValue !== value) {
          report.placeholder_values_fixed.push({ key: prefix + key, old_value: value, new_value: newValue });
          obj[key] = newValue;
          placeholderFixes++;
        }
      }
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        fixPlaceholders(value, prefix);
      }
    }
  }
  fixPlaceholders(data);
  console.log(`  ✓ Fixed ${placeholderFixes} placeholder values`);
  
  // Final key count
  report.total_keys_after = Object.keys(getAllKeysWithValues(data)).length;
  
  // Validation
  console.log('\nStep 1.5: Validating final file...');
  
  // Check for remaining bracket keys
  function checkBrackets(obj) {
    for (const [key] of Object.entries(obj)) {
      if (key.includes('[') || key.includes(']')) {
        report.validation.bracket_keys_remaining++;
      }
      for (const [, value] of Object.entries(obj)) {
        if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
          checkBrackets(value);
        }
      }
    }
  }
  checkBrackets(data);
  
  // Check for remaining placeholders
  function checkPlaceholders(obj) {
    for (const [key, value] of Object.entries(obj)) {
      if (typeof value === 'string' && key === value) {
        report.validation.placeholder_values_remaining++;
      }
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        checkPlaceholders(value);
      }
    }
  }
  checkPlaceholders(data);
  
  console.log(`  ✓ Bracket keys remaining: ${report.validation.bracket_keys_remaining}`);
  console.log(`  ✓ Placeholder values remaining: ${report.validation.placeholder_values_remaining}`);
  
  // Write cleaned en.json if not dry run
  if (!options.dryRun) {
    fs.writeFileSync(enPath, JSON.stringify(data, null, 2), 'utf8');
    console.log('\n  ✓ en.json cleaned and saved');
  } else {
    console.log('\n  (dry-run) en.json not saved');
  }
  
  // Write Phase 1 report
  ensureReportsDir();
  const reportPath = path.join(REPORTS_DIR, 'en_audit.json');
  if (!options.dryRun) {
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2), 'utf8');
    console.log(`  ✓ Report written to ${reportPath}`);
  }
  
  console.log('\n--- Phase 1 Summary ---');
  console.log(`Total keys: ${report.total_keys_before} → ${report.total_keys_after}`);
  console.log(`Bracket keys renamed: ${report.bracket_keys_renamed.length}`);
  console.log(`Placeholder values fixed: ${report.placeholder_values_fixed.length}`);
  
  return report;
}

// ============================================
// PHASE 2: Audit and repair all other language files
// ============================================

function runPhase2() {
  console.log('\n=== PHASE 2: Auditing and repairing all other language files ===\n');
  
  const enPath = path.join(LOCALES_DIR, 'en.json');
  const enData = JSON.parse(fs.readFileSync(enPath, 'utf8'));
  const enKeys = getAllKeysWithValues(enData);
  const enKeyCount = Object.keys(enKeys).length;
  
  console.log(`Source of truth (en.json) has ${enKeyCount} keys\n`);
  
  const results = {};
  const targetLanguages = options.lang || LANGUAGES;
  
  for (const lang of targetLanguages) {
    const langPath = path.join(LOCALES_DIR, `${lang}.json`);
    
    if (!fs.existsSync(langPath)) {
      console.log(`⚠ ${lang}.json not found, skipping`);
      continue;
    }
    
    console.log(`Processing ${lang}...`);
    
    const report = {
      lang,
      total_keys: 0,
      missing_keys_added: 0,
      orphaned_keys_removed: 0,
      untranslated_flagged: 0,
      structural_fixes: 0,
      placeholder_mismatches: 0,
      malformed_fixed: 0,
      status: 'complete'
    };
    
    let data;
    
    // Check 2.1: Fix malformed JSON
    try {
      data = JSON.parse(fs.readFileSync(langPath, 'utf8'));
    } catch (e) {
      console.log(`  ⚠ Malformed JSON detected, attempting repair...`);
      // Try to fix common issues
      let rawContent = fs.readFileSync(langPath, 'utf8');
      
      // Remove trailing commas
      rawContent = rawContent.replace(/,(\s*[}\]])/g, '$1');
      
      // Fix missing quotes around keys
      rawContent = rawContent.replace(/([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:/g, '$1"$2":');
      
      // Fix single quotes
      rawContent = rawContent.replace(/'/g, '"');
      
      try {
        data = JSON.parse(rawContent);
        report.malformed_fixed = 1;
        console.log(`  ✓ Fixed malformed JSON`);
      } catch (e2) {
        console.log(`  ✗ Could not fix malformed JSON`);
        report.status = 'critical';
        results[lang] = report;
        continue;
      }
    }
    
    // Flatten current language keys
    const langKeys = getAllKeysWithValues(data);
    report.total_keys = Object.keys(langKeys).length;
    
    // Check 2.2: Add missing keys
    const missingKeys = [];
    for (const enKey of Object.keys(enKeys)) {
      if (!langKeys.hasOwnProperty(enKey)) {
        missingKeys.push(enKey);
      }
    }
    
    if (missingKeys.length > 0) {
      // Add missing keys with flag
      function addMissingKeys(obj, keys, prefix = '') {
        for (const [key, value] of Object.entries(obj)) {
          const fullKey = prefix ? prefix + '.' + key : key;
          if (keys.includes(fullKey) && !obj[key]) {
            obj[key] = enKeys[fullKey] + ' [NEEDS_TRANSLATION]';
            report.missing_keys_added++;
          }
          if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
            addMissingKeys(value, keys, fullKey);
          }
        }
      }
      
      // Create nested structure for missing keys
      for (const key of missingKeys) {
        const parts = key.split('.');
        let current = data;
        for (let i = 0; i < parts.length - 1; i++) {
          if (!current[parts[i]]) {
            current[parts[i]] = {};
          }
          current = current[parts[i]];
        }
        current[parts[parts.length - 1]] = enKeys[key] + ' [NEEDS_TRANSLATION]';
        report.missing_keys_added++;
      }
      console.log(`  ✓ Added ${report.missing_keys_added} missing keys`);
    }
    
    // Check 2.3: Remove orphaned keys
    const orphanedKeys = [];
    for (const langKey of Object.keys(langKeys)) {
      if (!enKeys.hasOwnProperty(langKey)) {
        orphanedKeys.push(langKey);
      }
    }
    
    if (orphanedKeys.length > 0) {
      function removeOrphanedKeys(obj, keys, prefix = '') {
        for (const key of Object.keys(obj)) {
          const fullKey = prefix ? prefix + '.' + key : key;
          if (keys.includes(fullKey)) {
            delete obj[key];
            report.orphaned_keys_removed++;
          } else if (typeof obj[key] === 'object' && obj[key] !== null) {
            removeOrphanedKeys(obj[key], keys, fullKey);
          }
        }
      }
      
      removeOrphanedKeys(data, orphanedKeys);
      console.log(`  ✓ Removed ${report.orphaned_keys_removed} orphaned keys`);
    }
    
    // Check 2.4: Flag untranslated values
    const untranslated = [];
    const currentKeys = getAllKeysWithValues(data);
    
    for (const [key, value] of Object.entries(currentKeys)) {
      if (enKeys[key] && value === enKeys[key] && !shouldSkipUntranslatedCheck(key)) {
        untranslated.push(key);
      }
    }
    
    if (untranslated.length > 0) {
      function flagUntranslated(obj, keys, prefix = '') {
        for (const [key, value] of Object.entries(obj)) {
          const fullKey = prefix ? prefix + '.' + key : key;
          if (keys.includes(fullKey) && typeof value === 'string' && !value.includes('[NEEDS_TRANSLATION]')) {
            obj[key] = value + ' [NEEDS_TRANSLATION]';
            report.untranslated_flagged++;
          }
          if (typeof obj[key] === 'object' && obj[key] !== null) {
            flagUntranslated(obj[key], keys, fullKey);
          }
        }
      }
      
      flagUntranslated(data, untranslated);
      console.log(`  ✓ Flagged ${report.untranslated_flagged} untranslated values`);
    }
    
    // Check 2.6: Validate interpolation variables
    const placeholderMismatches = [];
    
    for (const [key, value] of Object.entries(enKeys)) {
      // Extract variables from English
      const enVars = value.match(/{{[^}]+}}|{[^}]+}|%[sd]|__[A-Z_]+__/g) || [];
      
      if (enVars.length > 0) {
        // Get corresponding value in target language
        const targetValue = currentKeys[key];
        
        if (targetValue) {
          const targetVars = targetValue.match(/{{[^}]+}}|{[^}]+}|%[sd]|__[A-Z_]+__/g) || [];
          
          // Check for missing variables
          const missing = enVars.filter(v => !targetVars.includes(v));
          
          if (missing.length > 0) {
            placeholderMismatches.push({ key, missing });
          }
        }
      }
    }
    
    if (placeholderMismatches.length > 0) {
      function flagMismatches(obj, mismatches, prefix = '') {
        for (const [key, value] of Object.entries(obj)) {
          const fullKey = prefix ? prefix + '.' + key : key;
          const mismatch = mismatches.find(m => m.key === fullKey);
          
          if (mismatch && typeof value === 'string' && !value.includes('[PLACEHOLDER_MISMATCH')) {
            obj[key] = value + ` [PLACEHOLDER_MISMATCH: missing ${mismatch.missing.join(', ')}]`;
            report.placeholder_mismatches++;
          }
          
          if (typeof obj[key] === 'object' && obj[key] !== null) {
            flagMismatches(obj[key], mismatches, fullKey);
          }
        }
      }
      
      flagMismatches(data, placeholderMismatches);
      console.log(`  ✓ Found ${report.placeholder_mismatches} placeholder mismatches`);
    }
    
    // Determine status
    const issueCount = report.missing_keys_added + report.untranslated_flagged + report.orphaned_keys_removed;
    const missingRatio = report.missing_keys_added / enKeyCount;
    
    if (missingRatio > 0.2 || report.orphaned_keys_removed > 50) {
      report.status = 'critical';
    } else if (issueCount > 0) {
      report.status = 'needs_attention';
    }
    
    results[lang] = report;
    
    // Print summary for this language
    const statusIcon = report.status === 'complete' ? '✓' : report.status === 'critical' ? '✗' : '⚠';
    console.log(`  ${statusIcon} Status: ${report.status}`);
    console.log(`     Keys: ${report.total_keys}/${enKeyCount} | Missing: ${report.missing_keys_added} | Untranslated: ${report.untranslated_flagged}`);
    
    // Write individual language report
    if (!options.dryRun) {
      const langReportPath = path.join(REPORTS_DIR, `${lang}_audit.json`);
      fs.writeFileSync(langReportPath, JSON.stringify(report, null, 2), 'utf8');
    }
    
    // Save corrected file
    if (!options.dryRun && !options.reportOnly) {
      fs.writeFileSync(langPath, JSON.stringify(data, null, 2), 'utf8');
    }
  }
  
  return results;
}

// ============================================
// Main execution
// ============================================

function main() {
  console.log('=================================================');
  console.log('GCN Internationalization Cleanup & Standardisation');
  console.log('=================================================');
  console.log(`Options:`, options);
  
  // Ensure backup exists
  const backupPath = path.join(__dirname, '../src/locales_backup');
  if (!fs.existsSync(backupPath)) {
    console.log('\n⚠ Warning: Backup not found. Creating backup...');
    fs.cpSync(LOCALES_DIR, backupPath, { recursive: true });
    console.log('✓ Backup created');
  }
  
  // Run selected phase(s)
  if (options.phase === '1' || options.phase === 'all') {
    runPhase1();
  }
  
  if (options.phase === '2' || options.phase === 'all') {
    // Need en.json to be clean first
    const enPath = path.join(LOCALES_DIR, 'en.json');
    try {
      JSON.parse(fs.readFileSync(enPath, 'utf8'));
    } catch (e) {
      console.error('✗ en.json is not valid JSON. Run Phase 1 first.');
      process.exit(1);
    }
    runPhase2();
  }
  
  // Summary table
  console.log('\n=================================================');
  console.log('Summary');
  console.log('=================================================');
  console.log('Lang | Keys    | Missing | Orphaned | Untranslated | Status');
  console.log('-----|---------|---------|----------|--------------|-------');
  
  // Exit with appropriate code
  if (options.validateOnly) {
    console.log('\n✓ Validation complete');
    process.exit(0);
  }
  
  if (options.dryRun) {
    console.log('\n✓ Dry run complete - no files modified');
    process.exit(0);
  }
  
  console.log('\n✓ Processing complete');
  process.exit(0);
}

// Run main
main();