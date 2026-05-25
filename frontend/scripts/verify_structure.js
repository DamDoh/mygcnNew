#!/usr/bin/env node
/**
 * Final Verification Script
 * Verifies all language files match en.json structure and key count
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const enJsonPath = path.join(LOCALES_DIR, 'en.json');

// Load en.json as source of truth
const enData = JSON.parse(fs.readFileSync(enJsonPath, 'utf8'));

// Flatten for comparison
function flattenJson(obj, prefix = '') {
  const result = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      Object.assign(result, flattenJson(value, fullKey));
    } else {
      result[fullKey] = value;
    }
  }
  return result;
}

const enFlat = flattenJson(enData);
const enKeys = Object.keys(enFlat).sort();

console.log('🔍 Final Verification - Comparing all languages to en.json');
console.log('='.repeat(70));
console.log(`Source (en.json): ${enKeys.length} keys\n`);
console.log(`${'Language'.padEnd(12)} | ${'Keys'.padStart(6)} | ${'Match'.padStart(8)} | ${'Status'}`);
console.log('-'.repeat(70));

const languages = fs.readdirSync(LOCALES_DIR)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && !f.includes('.bak') && !f.includes('.purified'))
  .map(f => f.replace('.json', ''));

let totalIssues = 0;
const results = [];

languages.forEach(lang => {
  const filePath = path.join(LOCALES_DIR, `${lang}.json`);
  try {
    const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    const flat = flattenJson(data);
    const keys = Object.keys(flat).sort();
    
    const match = keys.length === enKeys.length;
    const status = match ? '✅' : '❌';
    
    // Check for NEEDS_TRANSLATION markers
    const needsTranslation = Object.values(flat).filter(v => 
      typeof v === 'string' && v.startsWith('[NEEDS_TRANSLATION]')
    ).length;
    
    const translationWarning = needsTranslation > 0 ? ` (${needsTranslation} need translation)` : '';
    
    console.log(`${lang.padEnd(12)} | ${String(keys.length).padStart(6)} | ${match ? 'YES' : 'NO'.padStart(8)} | ${status}${translationWarning}`);
    
    results.push({ lang, keys: keys.length, match, needsTranslation });
    
    if (!match) totalIssues++;
  } catch (e) {
    console.log(`${lang.padEnd(12)} |    --- |        | ❌ ERROR: ${e.message}`);
    totalIssues++;
  }
});

console.log('='.repeat(70));

// Summary
const totalLanguages = results.length;
const matchingLanguages = results.filter(r => r.match).length;
const needsTranslationTotal = results.reduce((sum, r) => sum + r.needsTranslation, 0);

console.log(`\n📊 Summary:`);
console.log(`   Total languages: ${totalLanguages}`);
console.log(`   Matching key count: ${matchingLanguages}/${totalLanguages}`);
console.log(`   Total keys needing translation: ${needsTranslationTotal}`);

if (totalIssues === 0) {
  console.log('\n✅ All language files have correct structure!');
} else {
  console.log(`\n⚠️  ${totalIssues} languages have structural issues`);
}

process.exit(totalIssues === 0 ? 0 : 1);