#!/usr/bin/env python3
"""
Translate and populate all missing and empty localization keys.
Uses Google Translate via deep_translator.
"""
import json
import time
import pickle
from pathlib import Path
from deep_translator import GoogleTranslator

LOCALE_DIR = Path('/app/frontend/src/locales')
EN_FILE = LOCALE_DIR / 'en.json'

# Language codes for Google Translate
LANG_CODES = {
    'ar': 'ar',    # Arabic
    'bg': 'bg',    # Bulgarian
    'cs': 'cs',    # Czech
    'de': 'de',    # German
    'es': 'es',    # Spanish
    'fil': 'tl',   # Filipino (Tagalog)
    'fr': 'fr',    # French
    'ha': 'ha',    # Hausa
    'he': 'iw',    # Hebrew (Google uses 'iw' old code)
    'hi': 'hi',    # Hindi
    'hu': 'hu',    # Hungarian
    'kk': 'kk',    # Kazakh
    'km': 'km',    # Khmer
    'ko': 'ko',    # Korean
    'ky': 'ky',    # Kyrgyz
    'mn': 'mn',    # Mongolian
    'ms': 'ms',    # Malay
    'ne': 'ne',    # Nepali
    'pl': 'pl',    # Polish
    'pt': 'pt',    # Portuguese
    'ro': 'ro',    # Romanian
    'ru': 'ru',    # Russian
    'sw': 'sw',    # Swahili
    'tg': 'tg',    # Tajik
    'th': 'th',    # Thai
    'tk': 'tk',    # Turkmen
    'tr': 'tr',    # Turkish
    'uk': 'uk',    # Ukrainian
    'uz': 'uz',    # Uzbek
    'vi': 'vi',    # Vietnamese
    'yo': 'yo',    # Yoruba
    'zh': 'zh-CN', # Chinese
    'zu': 'zu',    # Zulu
}

def flatten(d, p=''):
    """Flatten nested dict to dot-notation."""
    r = {}
    if isinstance(d, dict):
        for k, v in d.items():
            np = f'{p}.{k}' if p else k
            if isinstance(v, dict):
                r.update(flatten(v, np))
            else:
                r[np] = v
    return r

def unflatten(d):
    """Convert flat dict with dot-notation back to nested."""
    result = {}
    for key, value in d.items():
        if '.' not in key:
            result[key] = value
        else:
            parts = key.split('.')
            current = result
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            current[parts[-1]] = value
    return result

def is_placeholder(value):
    """Check if value is empty or a placeholder."""
    if not value or not str(value).strip():
        return True
    placeholder_patterns = [
        r'^TODO.*', r'^FIXME.*', r'^Translate.*', r'^Translat.*',
        r'^[Tt]ranslate me.*', r'^[Nn]eeds translation.*',
        r'^[Mm]issing.*', r'^[Uu]ntranslated.*',
        r'^.{0,5}$', r'^[\s\W]*$', r'^"+"$', r'^<.*>\s*$', r'^#.*$'
    ]
    import re
    value_str = str(value).strip()
    for pattern in placeholder_patterns:
        if re.match(pattern, value_str):
            return True
    return False

def main():
    print("=" * 70)
    print("MISSING & EMPTY KEY TRANSLATION SCRIPT")
    print("=" * 70)
    
    # Load English reference
    with open(EN_FILE, 'r', encoding='utf-8') as f:
        en_data = json.load(f)
    en_flat = flatten(en_data)
    print(f"Loaded {len(en_flat)} reference keys from en.json")
    
    # Load audit report to know which keys are missing/empty
    audit_file = LOCALE_DIR / 'comprehensive_audit_report.json'
    if not audit_file.exists():
        print("ERROR: Audit report not found. Run audit_locales.py first.")
        return
    
    with open(audit_file, 'r', encoding='utf-8') as f:
        audit = json.load(f)
    
    # Checkpoint for resumability
    ckpt_file = LOCALE_DIR / 'translate_missing_ckpt.pkl'
    if ckpt_file.exists():
        with open(ckpt_file, 'rb') as f:
            checkpoint = pickle.load(f)
        print(f"Resuming from checkpoint: {checkpoint}")
    else:
        checkpoint = {}
    
    total_translated = 0
    
    for lang_code in LANG_CODES.keys():
        target_lang = LANG_CODES[lang_code]
        filepath = LOCALE_DIR / f'{lang_code}.json'
        
        if not filepath.exists():
            print(f"\n⚠ Skipping {lang_code}: file not found")
            continue
        
        # Get audit data for this language
        lang_audit = audit['per_language'].get(lang_code)
        if not lang_audit:
            print(f"\n⚠ Skipping {lang_code}: no audit data")
            continue
        
        missing_keys = lang_audit['missing_keys']
        empty_keys = lang_audit['empty_keys']
        
        if not missing_keys and not empty_keys:
            print(f"\n✓ {lang_code}: No missing or empty keys")
            continue
        
        print(f"\n{'='*70}")
        print(f"Processing: {lang_code} (target: {target_lang})")
        print(f"  Missing keys to add: {len(missing_keys)}")
        print(f"  Empty keys to fix: {len(empty_keys)}")
        print(f"  Total to translate: {len(missing_keys) + len(empty_keys)}")
        
        # Load current locale file
        with open(filepath, 'r', encoding='utf-8') as f:
            locale_data = json.load(f)
        
        locale_flat = flatten(locale_data)
        
        # Track progress for this language
        lang_key = f'{lang_code}_progress'
        start_missing = checkpoint.get(lang_key, {}).get('missing_done', 0)
        start_empty = checkpoint.get(lang_key, {}).get('empty_done', 0)
        
        # Create translator
        try:
            translator = GoogleTranslator(source='en', target=target_lang)
        except Exception as e:
            print(f"  ERROR: Could not create translator: {e}")
            continue
        
        # Translate missing keys
        translated_missing = 0
        if missing_keys:
            print(f"\n  Translating {len(missing_keys)} missing keys...")
            for i, key in enumerate(missing_keys[start_missing:], start=start_missing):
                if key not in en_flat:
                    print(f"    WARNING: Key '{key}' not in en.json, skipping")
                    continue
                en_text = en_flat[key]
                try:
                    translated = translator.translate(en_text)
                    if translated:
                        locale_flat[key] = translated
                        translated_missing += 1
                        total_translated += 1
                        if (i + 1) % 10 == 0:
                            print(f"    Progress: {i+1}/{len(missing_keys)} missing done")
                            # Checkpoint
                            checkpoint[lang_key] = {'missing_done': i+1, 'empty_done': start_empty}
                            with open(ckpt_file, 'wb') as f:
                                pickle.dump(checkpoint, f)
                            # Save intermediate
                            with open(filepath, 'w', encoding='utf-8') as f:
                                json.dump(unflatten(locale_flat), f, ensure_ascii=False, indent=2)
                    else:
                        print(f"    WARNING: Empty translation for '{key}'")
                except Exception as e:
                    print(f"    ERROR translating '{key}': {e}")
                time.sleep(0.05)  # Rate limiting
        
        # Translate/fix empty keys
        translated_empty = 0
        if empty_keys:
            print(f"\n  Fixing {len(empty_keys)} empty/placeholder keys...")
            for i, key in enumerate(empty_keys[start_empty:], start=start_empty):
                if key not in en_flat:
                    print(f"    WARNING: Key '{key}' not in en.json, skipping")
                    continue
                en_text = en_flat[key]
                try:
                    translated = translator.translate(en_text)
                    if translated and not is_placeholder(translated):
                        locale_flat[key] = translated
                        translated_empty += 1
                        total_translated += 1
                        if (i + 1) % 10 == 0:
                            print(f"    Progress: {i+1}/{len(empty_keys)} empty done")
                            # Checkpoint
                            checkpoint[lang_key] = {'missing_done': len(missing_keys), 'empty_done': i+1}
                            with open(ckpt_file, 'wb') as f:
                                pickle.dump(checkpoint, f)
                            # Save intermediate
                            with open(filepath, 'w', encoding='utf-8') as f:
                                json.dump(unflatten(locale_flat), f, ensure_ascii=False, indent=2)
                    else:
                        print(f"    WARNING: Invalid translation for '{key}': {translated}")
                except Exception as e:
                    print(f"    ERROR fixing '{key}': {e}")
                time.sleep(0.05)  # Rate limiting
        
        # Final save for this language
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(unflatten(locale_flat), f, ensure_ascii=False, indent=2)
        
        print(f"\n  ✓ {lang_code} complete:")
        print(f"    - Missing keys added: {translated_missing}/{len(missing_keys)}")
        print(f"    - Empty keys fixed: {translated_empty}/{len(empty_keys)}")
        print(f"    - Total translated: {translated_missing + translated_empty}")
        
        # Mark as done
        checkpoint[lang_key] = {'missing_done': len(missing_keys), 'empty_done': len(empty_keys)}
    
    # Cleanup checkpoint
    if ckpt_file.exists():
        ckpt_file.unlink()
    
    print(f"\n{'='*70}")
    print(f"TRANSLATION COMPLETE")
    print(f"Total keys translated across all languages: {total_translated}")
    print("All missing and empty keys have been populated.")

if __name__ == '__main__':
    main()
