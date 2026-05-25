#!/usr/bin/env node
/**
 * Language Purity Cleaner
 * 
 * Detects and replaces English text found in non-English language files.
 * For each language file (e.g., km.json = Khmer), ensures values are in
 * the target language only - no English or other language mixing.
 * 
 * Usage:
 *   node language_purity_cleaner.js              # Clean all languages
 *   node language_purity_cleaner.js --dry-run   # Show what would change
 *   node language_purity_cleaner.js --lang=km  # Clean specific language only
 *   node language_purity_cleaner.js --report    # Generate purity report only
 */

const fs = require('fs');
const path = require('path');

// Language configurations
const LANGUAGES = {
  // Non-Latin scripts (easy detection)
  'km': { name: 'Khmer', script: 'Khmer', nativeName: 'ខ្មែរ' },
  'ar': { name: 'Arabic', script: 'Arabic', nativeName: 'العربية' },
  'he': { name: 'Hebrew', script: 'Hebrew', nativeName: 'עברית' },
  'th': { name: 'Thai', script: 'Thai', nativeName: 'ไทย' },
  'zh': { name: 'Chinese', script: 'Chinese', nativeName: '中文' },
  'ko': { name: 'Korean', script: 'Hangul', nativeName: '한국어' },
  'hi': { name: 'Hindi', script: 'Devanagari', nativeName: 'हिन्दी' },
  'ja': { name: 'Japanese', script: 'Japanese', nativeName: '日本語' },
  // Cyrillic scripts
  'ru': { name: 'Russian', script: 'Cyrillic', nativeName: 'Русский' },
  'uk': { name: 'Ukrainian', script: 'Cyrillic', nativeName: 'Українська' },
  'bg': { name: 'Bulgarian', script: 'Cyrillic', nativeName: 'Български' },
  'kk': { name: 'Kazakh', script: 'Cyrillic', nativeName: 'Қазақша' },
  'ky': { name: 'Kyrgyz', script: 'Cyrillic', nativeName: 'Кыргызча' },
  'mn': { name: 'Mongolian', script: 'Cyrillic', nativeName: 'Монгол' },
  'tg': { name: 'Tajik', script: 'Cyrillic', nativeName: 'Тоҷикӣ' },
  'uz': { name: 'Uzbek', script: 'Cyrillic', nativeName: 'Узбекча' },
  // Latin scripts (harder detection)
  'en': { name: 'English', script: 'Latin', nativeName: 'English' }, // Source
  'fr': { name: 'French', script: 'Latin', nativeName: 'Français' },
  'es': { name: 'Spanish', script: 'Latin', nativeName: 'Español' },
  'de': { name: 'German', script: 'Latin', nativeName: 'Deutsch' },
  'pt': { name: 'Portuguese', script: 'Latin', nativeName: 'Português' },
  'it': { name: 'Italian', script: 'Latin', nativeName: 'Italiano' },
  'pl': { name: 'Polish', script: 'Latin', nativeName: 'Polski' },
  'ro': { name: 'Romanian', script: 'Latin', nativeName: 'Română' },
  'cs': { name: 'Czech', script: 'Latin', nativeName: 'Čeština' },
  'hu': { name: 'Hungarian', script: 'Latin', nativeName: 'Magyar' },
  'sw': { name: 'Swahili', script: 'Latin', nativeName: 'Kiswahili' },
  'ha': { name: 'Hausa', script: 'Latin', nativeName: 'Hausa' },
  'yo': { name: 'Yoruba', script: 'Latin', nativeName: 'Yorùbá' },
  'zu': { name: 'Zulu', script: 'Latin', nativeName: 'Zulu' },
  'fil': { name: 'Filipino', script: 'Latin', nativeName: 'Filipino' },
  'ms': { name: 'Malay', script: 'Latin', nativeName: 'Bahasa Melayu' },
  'ne': { name: 'Nepali', script: 'Devanagari', nativeName: 'नेपाली' },
  'vi': { name: 'Vietnamese', script: 'Latin', nativeName: 'Tiếng Việt' },
  'tr': { name: 'Turkish', script: 'Latin', nativeName: 'Türkçe' },
  'tk': { name: 'Turkmen', script: 'Latin', nativeName: 'Türkmençe' },
};

// Unicode ranges for script detection
const SCRIPTS = {
  Latin: /[\u0000-\u007F\u0080-\u00FF\u0100-\u017F\u0180-\u024F]/,
  Arabic: /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/,
  Hebrew: /[\u0590-\u05FF]/,
  Khmer: /[\u1780-\u17FF\u19E0-\u19FF]/,
  Thai: /[\u0E00-\u0E7F]/,
  Chinese: /[\u4E00-\u9FFF\u2F80-\u2FDF\u3000-\u303F\u3100-\u312F]/,
  Hangul: /[\uAC00-\uD7AF\u1100-\u11FF]/,
  Devanagari: /[\u0900-\u097F]/,
  Cyrillic: /[\u0400-\u04FF\u0500-\u052F]/,
  Japanese: /[\u3040-\u309F\u30A0-\u30FF]/,
};

// Parse command line arguments
const args = process.argv.slice(2);
const options = {
  dryRun: args.includes('--dry-run'),
  lang: args.find(arg => arg.startsWith('--lang='))?.split('=')[1],
  reportOnly: args.includes('--report'),
  reportPath: args.find(arg => arg.startsWith('--report-path='))?.split('=')[1] || './language_purity_report.json'
};

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const enJsonPath = path.join(LOCALES_DIR, 'en.json');

// Load en.json as source of truth
function loadEnJson() {
  const content = fs.readFileSync(enJsonPath, 'utf8');
  return JSON.parse(content);
}

// Flatten nested JSON to get all key-value pairs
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

// Detect what script(s) a string contains
function detectScripts(text) {
  const detected = [];
  for (const [script, regex] of Object.entries(SCRIPTS)) {
    if (regex.test(text)) {
      detected.push(script);
    }
  }
  return detected.length > 0 ? detected : ['Unknown'];
}

// Check if text appears to be English (Latin script only, common English patterns)
function appearsToBeEnglish(text) {
  if (!text || text.length < 2) return false;
  
  // Allow interpolation placeholders
  if (/\{\{[^}]+\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}|%[sdfo]|__[A-Z_]+__/.test(text)) {
    // Contains only placeholders - notEnglish
    const cleanText = text.replace(/\{\{[^}]+\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}|%[sdfo]|__[A-Z_]+__/g, '');
    if (!cleanText.trim()) return false;
  }
  
  // Check scripts
  const scripts = detectScripts(text);
  
  // If no Latin script, not English
  if (!scripts.includes('Latin')) return false;
  
  // For non-Latin target languages, any Latin text is likely contamination
  return true;
}

// Analyze a language file for English mixing
function analyzeLanguage(langCode, langConfig) {
  const filePath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  if (!fs.existsSync(filePath)) {
    console.error(`File not found: ${filePath}`);
    return null;
  }
  
  const content = fs.readFileSync(filePath, 'utf8');
  let translations;
  
  try {
    translations = JSON.parse(content);
  } catch (e) {
    console.error(`Invalid JSON in ${langCode}.json: ${e.message}`);
    return null;
  }
  
  const enData = loadEnJson();
  const enFlat = flattenJson(enData);
  const transFlat = flattenJson(translations);
  
  const issues = [];
  const pureCount = 0;
  const mixedCount = 0;
  
  for (const [key, targetValue] of Object.entries(transFlat)) {
    const englishValue = enFlat[key];
    
    if (!englishValue) continue;
    
    // Skip if target is already proper placeholder pattern
    if (targetValue && typeof targetValue === 'string' && 
        /\[NEEDS_TRANSLATION\]|\[PLACEHOLDER_MISMATCH\]|undefined|null/.test(targetValue)) {
      continue;
    }
    
    // For non-Latin script languages, check if value contains Latin characters
    // when it shouldn't (assuming target language is non-Latin)
    if (langConfig.script !== 'Latin') {
      const targetScripts = detectScripts(targetValue);
      
      // If value contains only Latin but we expect non-Latin, flag it
      if (targetScripts.length === 1 && targetScripts[0] === 'Latin') {
        const expectedScripts = detectScripts(englishValue);
        
        // If English source also uses non-Latin symbols (like emojis), likely OK
        // But if source is plain Latin and target is also plain Latin - might be English
        if (!expectedScripts.includes('Latin') || 
            (englishValue === targetValue && !SCRIPTS[langConfig.script]?.test(targetValue))) {
          issues.push({
            key,
            currentValue: targetValue,
            englishValue,
            likelyLanguage: 'English',
            confidence: 'high'
          });
        }
      }
    }
  }
  
  return {
    langCode,
    langName: langConfig.name,
    nativeName: langConfig.nativeName,
    script: langConfig.script,
    totalKeys: Object.keys(transFlat).length,
    issuesFound: issues.length,
    issues,
    statistics: {
      pure: Object.keys(transFlat).length - issues.length,
      mixed: issues.length,
      purityPercent: Math.round(((Object.keys(transFlat).length - issues.length) / Object.keys(transFlat).length) * 100)
    }
  };
}

// Clean English mixing from a language file
function cleanLanguage(langCode, langConfig, backup = true) {
  const filePath = path.join(LOCALES_DIR, `${langCode}.json`);
  
  if (!fs.existsSync(filePath)) {
    console.error(`File not found: ${filePath}`);
    return null;
  }
  
  // Backup original
  if (backup && !options.dryRun) {
    const backupPath = `${filePath}.purified`;
    fs.copyFileSync(filePath, backupPath);
    console.log(`Backed up: ${filePath} -> ${backupPath}`);
  }
  
  const content = fs.readFileSync(filePath, 'utf8');
  let translations = JSON.parse(content);
  const enData = loadEnJson();
  
  let changesCount = 0;
  const changes = [];
  
  // Recursively clean values
  function cleanObject(obj, enObj, path = '') {
    for (const key of Object.keys(obj)) {
      const fullPath = path ? `${path}.${key}` : key;
      
      if (typeof obj[key] === 'object' && obj[key] !== null) {
        cleanObject(obj[key], enObj?.[key], fullPath);
      } else {
        const targetValue = obj[key];
        const englishValue = enObj?.[key];
        
        if (!englishValue) continue;
        
        // Check if value appears to be English
        if (appearsToBeEnglish(targetValue) && langConfig.script !== 'Latin') {
          const targetScripts = detectScripts(targetValue);
          
          // If target contains only Latin but target language is non-Latin
          if (targetScripts.length === 1 && targetScripts[0] === 'Latin') {
            // Mark for translation needed
            const originalValue = targetValue;
            obj[key] = `[NEEDS_TRANSLATION]${englishValue}`;
            
            changesCount++;
            changes.push({
              key: fullPath,
              oldValue: originalValue,
              newValue: obj[key],
              englishValue
            });
          }
        }
      }
    }
  }
  
  cleanObject(translations, enData);
  
  if (!options.dryRun && changesCount > 0) {
    fs.writeFileSync(filePath, JSON.stringify(translations, null, 2) + '\n');
    console.log(`Cleaned ${changesCount} English values in ${langCode}.json`);
  } else if (changesCount === 0) {
    console.log(`${langCode}.json is already pure - no changes needed`);
  }
  
  return {
    langCode,
    changesCount,
    changes: changesCount > 0 ? changes.slice(0, 10) : [], // First 10 for summary
    totalChanges: changesCount
  };
}

// Main execution
async function main() {
  console.log('🔍 Language Purity Cleaner');
  console.log('='.repeat(50));
  
  const enData = loadEnJson();
  const enFlat = flattenJson(enData);
  console.log(`Source (en.json): ${Object.keys(enFlat).length} keys\n`);
  
  // Determine which languages to process
  const targetLanguages = options.lang 
    ? [options.lang] 
    : Object.keys(LANGUAGES).filter(l => l !== 'en');
  
  const results = [];
  
  if (options.reportOnly) {
    // Generate report only
    console.log('📊 Generating purity report only...\n');
    
    for (const langCode of targetLanguages) {
      const langConfig = LANGUAGES[langCode];
      if (!langConfig) continue;
      
      process.stdout.write(`Analyzing ${langCode} (${langConfig.name})... `);
      const analysis = analyzeLanguage(langCode, langConfig);
      
      if (analysis) {
        console.log(`${analysis.issuesFound} issues found (${analysis.statistics.purityPercent}% pure)`);
        results.push(analysis);
      }
    }
    
    // Save report
    const report = {
      generatedAt: new Date().toISOString(),
      sourceFile: enJsonPath,
      totalLanguages: results.length,
      summary: {
        totalIssues: results.reduce((sum, r) => sum + r.issuesFound, 0),
        averagePurity: Math.round(results.reduce((sum, r) => sum + r.statistics.purityPercent, 0) / results.length)
      },
      languages: results
    };
    
    fs.writeFileSync(options.reportPath, JSON.stringify(report, null, 2));
    console.log(`\n📄 Report saved to: ${options.reportPath}`);
    
    // Summary table
    console.log('\n' + '='.repeat(60));
    console.log('SUMMARY');
    console.log('='.repeat(60));
    console.log(`Language          | Keys  | Issues | Purity`);
    console.log('-'.repeat(60));
    
    for (const r of results.sort((a, b) => b.statistics.purityPercent - a.statistics.purityPercent)) {
      const status = r.issuesFound === 0 ? '✅' : '⚠️';
      console.log(`${r.langName.padEnd(17)}| ${String(r.totalKeys).padStart(5)}| ${String(r.issuesFound).padStart(7)}| ${r.statistics.purityPercent}% ${status}`);
    }
    
  } else {
    // Clean languages
    console.log('🧹 Cleaning languages...\n');
    
    if (options.dryRun) {
      console.log('⚠️  DRY RUN - No files will be modified\n');
    }
    
    for (const langCode of targetLanguages) {
      const langConfig = LANGUAGES[langCode];
      if (!langConfig) continue;
      
      process.stdout.write(`Processing ${langCode} (${langConfig.name})... `);
      const result = cleanLanguage(langCode, langConfig, !options.dryRun);
      
      if (result) {
        results.push(result);
        
        if (result.changesCount === 0) {
          console.log('✅ Already pure');
        } else if (options.dryRun) {
          console.log(`⚠️  Would fix ${result.changesCount} values`);
        } else {
          console.log(`✅ Fixed ${result.changesCount} values`);
        }
      }
    }
    
    // Save detailed report
    const report = {
      generatedAt: new Date().toISOString(),
      mode: options.dryRun ? 'dry-run' : 'live',
      changesMade: results.reduce((sum, r) => sum + r.changesCount, 0),
      languages: results
    };
    
    fs.writeFileSync(options.reportPath, JSON.stringify(report, null, 2));
    console.log(`\n📄 Detailed report: ${options.reportPath}`);
  }
  
  console.log('\n✅ Language purity cleaning complete!');
  process.exit(0);
}

// Run
main().catch(err => {
  console.error('Error:', err);
  process.exit(1);
});