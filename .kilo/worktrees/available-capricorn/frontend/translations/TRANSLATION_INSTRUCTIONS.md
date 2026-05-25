# Translation Instructions for GCN Application

## Overview
This directory contains translation files for the Global Council of Nations (GCN) application. All 32 language files must maintain the same key structure as the English source (en.json).

## File Structure

### /export
- Contains the English source file (en.json) that serves as the reference
- All translations must map to keys in this file

### /to_translate
- Per-language JSON files containing:
  - `meta`: Language metadata (name, direction, Google Translate code)
  - `translations`: Key-value pairs with source English and current translation
  - `translated`: Boolean indicating if a translation exists

### /templates
- Import template and example format

## Translation Workflow

### Step 1: Use Google Translate as Starting Point
Each language has a Google Translate code:
- Arabic (ar) → ar
- Chinese (zh) → zh-CN
- German (de) → de
- etc.

### Step 2: Human Review Required
After machine translation, human translators must:
1. Review each translated string for accuracy
2. Ensure cultural appropriateness
3. Fix any grammatical issues
4. Verify proper punctuation and formatting

### Step 3: Import Translations
Place completed translation files in /imported directory, then run:
```bash
node import_translations.js
```

## Important Guidelines

1. **Preserve Key Structure**: Never modify translation keys (e.g., "common.save")
2. **Interpolation**: Keep {{count}}, {{name}} placeholders intact
3. **HTML**: Preserve any HTML tags like <strong>, <em>
4. **Plurals**: Some languages have complex pluralization (see ICU MessageFormat)
5. **RTL Languages**: Arabic (ar), Hebrew (he) require RTL support
6. **Date/Time**: Use locale-appropriate formatting
7. **Currency**: Use appropriate currency symbols

## Language List

| Code | Language | Direction | Status |
|------|----------|-----------|--------|
| ar | Arabic | RTL | Needs Review |
| bg | Bulgarian | LTR | Needs Review |
| cs | Czech | LTR | Needs Review |
| de | German | LTR | Needs Review |
| es | Spanish | LTR | Needs Review |
| fil | Filipino | LTR | Needs Review |
| fr | French | LTR | Needs Review |
| ha | Hausa | LTR | Needs Review |
| he | Hebrew | RTL | Needs Review |
| hi | Hindi | LTR | Needs Review |
| hu | Hungarian | LTR | Needs Review |
| kk | Kazakh | LTR | Needs Review |
| km | Khmer | LTR | Needs Review |
| ko | Korean | LTR | Needs Review |
| ky | Kyrgyz | LTR | Needs Review |
| mn | Mongolian | LTR | Needs Review |
| ms | Malay | LTR | Needs Review |
| ne | Nepali | LTR | Needs Review |
| pl | Polish | LTR | Needs Review |
| pt | Portuguese | LTR | Needs Review |
| ro | Romanian | LTR | Needs Review |
| ru | Russian | LTR | Needs Review |
| sw | Swahili | LTR | Needs Review |
| tg | Tajik | LTR | Needs Review |
| th | Thai | LTR | Needs Review |
| tk | Turkmen | LTR | Needs Review |
| tr | Turkish | LTR | Needs Review |
| uk | Ukrainian | LTR | Needs Review |
| uz | Uzbek | LTR | Needs Review |
| vi | Vietnamese | LTR | Needs Review |
| yo | Yoruba | LTR | Needs Review |
| zh | Chinese | LTR | Needs Review |
| zu | Zulu | LTR | Needs Review |

## Quality Checks

Before importing, verify:
- ✓ All keys from en.json are present
- ✓ No extra keys added
- ✓ No empty values (except where intentional)
- ✓ No garbled/mixed language text
- ✓ Proper character encoding (UTF-8)

## Contact
For questions about translation standards, refer to the i18n best practices documentation.
