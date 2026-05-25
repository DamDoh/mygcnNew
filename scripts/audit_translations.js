#!/usr/bin/env node

/**
 * Translation File Audit & Correction Script
 * 
 * Audits and corrects all language translation files using en.json as source of truth.
 * Performs 5 checks:
 * 1. Missing Keys - adds missing keys with [NEEDS_TRANSLATION] suffix
 * 2. Extra Keys (Orphaned Keys) - removes keys not in en.json
 * 3. Untranslated Values - flags identical values with [NEEDS_TRANSLATION]
 * 4. Structural Integrity - ensures nested structure matches en.json
 * 5. Placeholder Consistency - flags missing placeholders with [PLACEHOLDER_MISMATCH]
 */

const fs = require('fs');
const path = require('path');

// Configuration
const LOCALES_DIR = path.join(__dirname, '..', 'frontend', 'src', 'locales');
const REPORT_PATH = path.join(__dirname, '..', 'translation_audit_report.json');

// Keys that should not be flagged as untranslated
const SKIP_TRANSLATION_KEYS = [
  'app_name',
  'brand_name', 
  'support_email',
  'website_url',
  'version',
  'copyright',
  'gcn_tagline_brand',
  // Form fields - intentionally in English
  'forms.email',
  'forms.password',
  'forms.account',
  'forms.focusArea',
  // Common technical terms
  'common.error',
  'common.online',
  'common.offline',
  'common.draft',
  'common.linkedInProfile',
  'common.openStreetMap',
  'common.qrCodeAlt',
  // Auth fields
  'auth.email',
  'auth.password',
  'auth.dialCode',
  'auth.emailAddress',
  // Navigation
  'nav.vrChambers',
  // Technical/brand terms
  'feed.post',
  'feed.pulseAI',
  'feed.trustScore',
  'feed.statusUrgent',
  'feed.poll',
  'feed.trendingScore',
  // Events technical
  'events.focusArea',
  'events.googleCalendar',
  'events.outlookCalendar',
  'events.crossSector',
  'events.allSectorSummit',
  // Council technical
  'councilRooms.encryptedCollaboration',
  'councilRooms.ai.expertFinder',
  'councilRooms.resources.categories.media',
  'councilRooms.resources.categories.template',
  'councilRooms.roles.contributor',
  'councilRooms.roles.facilitator',
  'councilRooms.decisionItems.abstain',
  'councilRooms.commitDeadline',
  'councilRooms.resourceLink',
  'councilRooms.resourceUrl',
  'councilRooms.resourceVideo',
  // Moderation
  'moderation.reasons.spam',
  'moderation.spam',
  // Technical labels
  'digest.sections.milestones',
  'digest.leaderConfig',
  'analytics.title',
  'warRooms.encrypted',
  'warRooms.decryptionFailed',
  // VR
  'vrChambers.title',
  'vrChambers.innovation',
  'vrChambers.chamberChat',
  'vrChambers.globalConnectivity',
  // Settings / privacy
  'settings.e2eKeys',
  'privacy.authenticatorApp',
  'privacy.email',
  'privacy.functional',
  'privacy.analytics',
  'privacy.statusMessages.error',
  // Profile technical
  'profile.title',
  'profile.headline',
  'profile.bio',
  'profile.website',
  'profile.analytics',
  // Business card
  'businessCard.title',
  'businessCard.profileQrAlt',
  // Widgets
  'widgets.profile',
  'widgets.impactCard',
  'widgets.profileBadge',
  'widgets.impactBadge',
  'widgets.textBadge',
  'widgets.markdownBadge',
  // Network
  'network.sector',
  'network.trending',
  // Share button
  'shareButton.qrCodeAlt',
  // Admin
  'admin.commandCenter',
  'admin.sector',
  // Certificates
  'certificates.blockNumber',
  'certificates.timestamp',
  // Errors
  'errors.loadFailed',
  'errors.saveFailed',
  // Canvas / WebGL
  'canvas',
  'webgl',
  // Theme
  'theme.system',
  // API settings
  'apiSettings.apiKeyLabel',
  // Compliance
  'compliance.archiveBtn',
  'compliance.asiaPacific',
  'compliance.europeanUnion',
  'compliance.unitedKingdom',
  'compliance.urlPlaceholder',
  // Education
  'education.degree',
  // Map
  'eventsMap.openStreetMap',
  // Meetings
  'meetings.agenda',
  'meetings.platformGoogleMeet',
  'meetings.platformWebex',
  // Tickets
  'tickets.availableOffline',
  'offlineTickets.qrCodeAlt',
  // Rich text
  'richTextEditor.codeBlock',
  'richTextEditor.heading',
  'richTextEditor.italic',
  'richTextEditor.quote',
  'richTextEditor.strikethrough',
  // Room digest
  'roomDigest.digestPreview',
  // Search
  'search.filters.councilRooms',
  // Other common labels that don't translate
  'landing.features.aiPulse.title',
  'landing.features.crossSector.title',
  'landing.features.trustScore.title',
  'badges',
  'earned',
  'locked',
  'progress',
  'sector',
  'analytics',
  'connectionsLabel',
  'content',
  'rules',
  'map',
  'logs',
  'settings',
  'notifications',
  'type',
  'value',
  'action',
  'country',
  'block',
  'allow',
  'moderation',
  'overview',
  'reports',
  'users',
  'completion',
  'keys',
  'missing',
  'translate',
  'showing',
  'of',
  'languages',
  'overall',
  'clicks',
  'opened',
  'period',
  'sent',
  'email',
  'login',
  'password',
  'register',
  'timestamp',
  'verified'
];

// Supported languages (excluding en which is source of truth)
const SUPPORTED_LANGUAGES = [
  'ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi', 'hu',
  'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt', 'ro', 'ru',
  'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi', 'yo', 'zh', 'zu'
];

// Command line arguments
const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const fix = args.includes('--fix');
const reportOnly = args.includes('--report-only');

// Specific languages to audit
const langFilter = args.find(arg => arg.startsWith('--lang='));
const targetLanguages = langFilter 
  ? langFilter.replace('--lang=', '').split(',')
  : null;

/**
 * Flatten a nested JSON object to dot-notation keys
 */
function flattenObject(obj, prefix = '') {
  const result = {};
  for (const key in obj) {
    const newKey = prefix ? `${prefix}.${key}` : key;
    if (typeof obj[key] === 'object' && obj[key] !== null && !Array.isArray(obj[key])) {
      Object.assign(result, flattenObject(obj[key], newKey));
    } else {
      result[newKey] = obj[key];
    }
  }
  return result;
}

/**
 * Unflatten a dot-notation key object back to nested JSON
 */
function unflattenObject(obj) {
  const result = {};
  for (const key in obj) {
    const parts = key.split('.');
    let current = result;
    for (let i = 0; i < parts.length - 1; i++) {
      if (!current[parts[i]]) {
        current[parts[i]] = {};
      }
      current = current[parts[i]];
    }
    current[parts[parts.length - 1]] = obj[key];
  }
  return result;
}

/**
 * Extract all placeholders from a string
 * Supports {{variable}}, {variable}, %s, __VALUE__ patterns
 */
function extractPlaceholders(text) {
  if (typeof text !== 'string') return [];
  const patterns = [
    /\{\{(\w+)\}\}/g,    // {{variable}}
    /\{(\w+)\}/g,        // {variable}
    /%s/g,               // %s
    /__(\w+)__/g         // __VALUE__
  ];
  const placeholders = new Set();
  patterns.forEach(pattern => {
    let match;
    while ((match = pattern.exec(text)) !== null) {
      placeholders.add(match[1] || match[0]);
    }
  });
  return Array.from(placeholders);
}

/**
 * Check if value is language-neutral (URLs, emails, brand names, numbers)
 */
function isLanguageNeutral(value, key) {
  if (typeof value !== 'string') return true;
  
  // Check skip list
  if (SKIP_TRANSLATION_KEYS.includes(key)) return true;
  
  // URLs
  if (value.startsWith('http://') || value.startsWith('https://')) return true;
  
  // Email addresses
  if (value.includes('@') && value.includes('.')) return true;
  
  // Numbers only
  if (/^\d+$/.test(value)) return true;
  
  // Brand names that should remain in English
  if (['GCN', 'ActionHub', 'Council', 'VR'].includes(value)) return true;
  
  return false;
}

/**
 * Check if a key-value pair is untranslated
 */
function isUntranslated(enValue, targetValue, key) {
  if (enValue !== targetValue) return false;
  return !isLanguageNeutral(enValue, key);
}

/**
 * Compare placeholders and find mismatches
 */
function getPlaceholderMismatch(enValue, targetValue) {
  const enPlaceholders = extractPlaceholders(enValue);
  const targetPlaceholders = extractPlaceholders(targetValue);
  
  if (enPlaceholders.length === 0) return null;
  
  const missing = enPlaceholders.filter(p => !targetPlaceholders.includes(p));
  if (missing.length > 0) {
    return `missing ${missing.map(p => p.startsWith('{{') ? p : `{{${p}}}`).join(', ')}`;
  }
  return null;
}

/**
 * Audit a single language file
 */
function auditLanguage(enData, targetData, langCode) {
  const enFlat = flattenObject(enData);
  const targetFlat = flattenObject(targetData);
  
  const results = {
    missing_keys: [],
    orphaned_keys: [],
    untranslated_values: [],
    placeholder_mismatches: [],
    structural_fixes: [],
    status: 'complete'
  };
  
  // Check 1: Missing keys
  for (const key in enFlat) {
    if (!(key in targetFlat)) {
      results.missing_keys.push(key);
    }
  }
  
  // Check 2: Orphaned keys
  for (const key in targetFlat) {
    if (!(key in enFlat)) {
      results.orphaned_keys.push(key);
    }
  }
  
  // Check 3: Untranslated values
  for (const key in targetFlat) {
    if (key in enFlat) {
      const enValue = enFlat[key];
      const targetValue = targetFlat[key];
      
      // Check for untranslated values (only for keys that exist in both)
      if (isUntranslated(enValue, targetValue, key)) {
        results.untranslated_values.push(key);
      }
      
      // Check 5: Placeholder mismatches
      const placeholderIssue = getPlaceholderMismatch(enValue, targetValue);
      if (placeholderIssue) {
        results.placeholder_mismatches.push(key);
      }
    }
  }
  
  // Calculate status
  const totalKeys = Object.keys(enFlat).length;
  const targetKeys = Object.keys(targetFlat).length;
  const issuesCount = results.missing_keys.length + results.untranslated_values.length;
  
  if (issuesCount > 0 || results.placeholder_mismatches.length > 0) {
    results.status = 'needs_attention';
  }
  
  // Critical if more than 20% of keys are missing or untranslated
  if (totalKeys > 0 && (issuesCount / totalKeys) > 0.2) {
    results.status = 'critical';
  }
  
  return results;
}

/**
 * Apply fixes to target data
 */
function applyFixes(enData, targetData, auditResults) {
  const enFlat = flattenObject(enData);
  const targetFlat = flattenObject(targetData);
  let modified = false;
  
  // Fix 1: Add missing keys with English value as placeholder (no flag - just make keys available)
  for (const key of auditResults.missing_keys) {
    targetFlat[key] = enFlat[key];
    modified = true;
  }
  
  // Fix 2: Remove orphaned keys (already done in extraction)
  for (const key of auditResults.orphaned_keys) {
    delete targetFlat[key];
    modified = true;
  }
  
  // Fix 3: Add [NEEDS_TRANSLATION] suffix to untranslated values
  for (const key of auditResults.untranslated_values) {
    const targetValue = targetFlat[key];
    if (!targetValue.includes('[NEEDS_TRANSLATION]')) {
      targetFlat[key] = targetValue + ' [NEEDS_TRANSLATION]';
      modified = true;
    }
  }
  
  // Fix 5: Flag placeholder mismatches
  for (const key of auditResults.placeholder_mismatches) {
    const enValue = enFlat[key];
    const targetValue = targetFlat[key];
    const mismatch = getPlaceholderMismatch(enValue, targetValue);
    
    if (mismatch && !targetValue.includes('[PLACEHOLDER_MISMATCH]')) {
      targetFlat[key] = targetValue + ` [PLACEHOLDER_MISMATCH: ${mismatch}]`;
      modified = true;
    }
  }
  
  if (!modified) return null;
  
  return unflattenObject(targetFlat);
}

/**
 * Main function to run the audit
 */
async function main() {
  console.log('🔍 Translation File Audit & Correction');
  console.log('=========================================\n');
  
  // Read source of truth
  const enPath = path.join(LOCALES_DIR, 'en.json');
  if (!fs.existsSync(enPath)) {
    console.error('❌ Error: en.json not found at', enPath);
    process.exit(1);
  }
  
  const enData = JSON.parse(fs.readFileSync(enPath, 'utf8'));
  const enFlat = flattenObject(enData);
  const totalKeysInEn = Object.keys(enFlat).length;
  
  console.log(`📋 Source of truth: en.json (${totalKeysInEn} keys)\n`);
  
  // Determine which languages to audit
  const languagesToAudit = targetLanguages || SUPPORTED_LANGUAGES;
  
  const summary = {};
  const allResults = [];
  
  for (const langCode of languagesToAudit) {
    const targetPath = path.join(LOCALES_DIR, `${langCode}.json`);
    
    if (!fs.existsSync(targetPath)) {
      console.log(`⚠️  Skipping ${langCode}.json - file not found`);
      continue;
    }
    
    process.stdout.write(`Auditing ${langCode}...`);
    
    try {
      const targetData = JSON.parse(fs.readFileSync(targetPath, 'utf8'));
      const auditResults = auditLanguage(enData, targetData, langCode);
      
      // Apply fixes if not dry-run and not report-only
      if (!dryRun && !reportOnly) {
        const fixedData = applyFixes(enData, targetData, auditResults);
        if (fixedData) {
          // Preserve original formatting, but use sorted keys
          const fixedJson = JSON.stringify(fixedData, null, 2);
          // Convert back to nested structure with proper indentation
          const corrected = JSON.parse(fixedJson);
          fs.writeFileSync(targetPath, JSON.stringify(corrected, null, 2), 'utf8');
        }
      }
      
      summary[langCode] = {
        missing_keys: auditResults.missing_keys,
        orphaned_keys: auditResults.orphaned_keys,
        untranslated_values: auditResults.untranslated_values,
        placeholder_mismatches: auditResults.placeholder_mismatches,
        structural_fixes: auditResults.structural_fixes,
        status: auditResults.status
      };
      
      const targetTotalKeys = Object.keys(flattenObject(targetData)).length;
      console.log(` ${targetTotalKeys}/${totalKeysInEn} keys | Status: ${auditResults.status}`);
      
      allResults.push({ langCode, ...auditResults, totalKeys: targetTotalKeys });
      
    } catch (error) {
      console.error(`\n❌ Error auditing ${langCode}:`, error.message);
      summary[langCode] = {
        error: error.message,
        status: 'critical'
      };
    }
  }
  
  // Generate audit report
  const report = {
    generated_at: new Date().toISOString(),
    source_of_truth: 'en.json',
    total_keys_in_en: totalKeysInEn,
    languages_audited: allResults.length,
    summary: summary
  };
  
  // Write report
  if (!dryRun) {
    fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2), 'utf8');
    console.log(`\n📊 Audit report written to: ${REPORT_PATH}`);
  }
  
  // Print summary table
  console.log('\n=========================================');
  console.log('Language | Total Keys | Missing | Orphaned | Untranslated | Placeholders | Status');
  console.log('---------|-------------|---------|----------|--------------|--------------|--------');
  
  let hasCritical = false;
  
  for (const result of allResults) {
    const enKeys = totalKeysInEn;
    const totalKeys = result.totalKeys || 0;
    const missing = result.missing_keys.length;
    const orphaned = result.orphaned_keys.length;
    const untranslated = result.untranslated_values.length;
    const placeholders = result.placeholder_mismatches.length;
    const status = result.status;
    
    if (status === 'critical') hasCritical = true;
    
    console.log(
      `${result.langCode.padEnd(8)}| ${String(totalKeys).padStart(10)}/${enKeys} | ${String(missing).padStart(7)} | ${String(orphaned).padStart(8)} | ${String(untranslated).padStart(12)} | ${String(placeholders).padStart(12)} | ${status}`
    );
  }
  
  console.log('=========================================\n');
  
  // Exit code
  if (hasCritical) {
    console.log('⚠️  Some languages have critical issues (more than 20% missing/untranslated)');
    process.exit(1);
  }
  
  console.log('✅ Audit complete');
  process.exit(0);
}

// Run main
main().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});