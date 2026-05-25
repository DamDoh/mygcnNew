#!/usr/bin/env python3
"""
Parallel translation of missing/empty keys across multiple languages.
Splits work into batches to speed up translation while respecting rate limits.
"""
import json
import time
import pickle
import multiprocessing
from pathlib import Path
from deep_translator import GoogleTranslator

LOCALE_DIR = Path('/app/frontend/src/locales')
EN_FILE = LOCALE_DIR / 'en.json'

# All languages to process
ALL_LANGS = {
    'ar': 'ar',    # Arabic
    'bg': 'bg',    # Bulgarian
    'cs': 'cs',    # Czech
    'de': 'de',    # German
    'es': 'es',    # Spanish
    'fil': 'tl',   # Filipino
    'fr': 'fr',    # French
    'ha': 'ha',    # Hausa
    'he': 'iw',    # Hebrew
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
    if not value or not str(value).strip():
        return True
    import re
    placeholder_patterns = [
        r'^TODO.*', r'^FIXME.*', r'^Translate.*', r'^Translat.*',
        r'^[Tt]ranslate me.*', r'^[Nn]eeds translation.*',
        r'^[Mm]issing.*', r'^[Uu]ntranslated.*',
        r'^.{0,5}$', r'^[\s\W]*$', r'^"+"$', r'^<.*>\s*$', r'^#.*$'
    ]
    value_str = str(value).strip()
    for pattern in placeholder_patterns:
        if re.match(pattern, value_str):
            return True
    return False

def translate_language_batch(lang_code_list, en_flat, audit, start_idx=0):
    """Translate a batch of languages."""
    for lang_code in lang_code_list[start_idx:]:
        target_lang = ALL_LANGS[lang_code]
        filepath = LOCALE_DIR / f'{lang_code}.json'
        
        if not filepath.exists():
            print(f"[{lang_code}] File not found, skipping")
            continue
        
        lang_audit = audit['per_language'].get(lang_code)
        if not lang_audit:
            print(f"[{lang_code}] No audit data, skipping")
            continue
        
        missing_keys = lang_audit['missing_keys']
        empty_keys = lang_audit['empty_keys']
        
        if not missing_keys and not empty_keys:
            print(f"[{lang_code}] No work needed")
            continue
        
        print(f"[{lang_code}] Starting: {len(missing_keys)} missing + {len(empty_keys)} empty")
        
        # Load current file
        with open(filepath, 'r', encoding='utf-8') as f:
            locale_data = json.load(f)
        locale_flat = flatten(locale_data)
        
        # Create translator
        try:
            translator = GoogleTranslator(source='en', target=target_lang)
        except Exception as e:
            print(f"[{lang_code}] ERROR creating translator: {e}")
            continue
        
        translated_count = 0
        
        # Process missing keys
        for key in missing_keys:
            if key not in en_flat:
                continue
            en_text = en_flat[key]
            try:
                result = translator.translate(en_text)
                if result and not is_placeholder(result):
                    locale_flat[key] = result
                    translated_count += 1
                time.sleep(0.05)  # Rate limit
            except Exception as e:
                print(f"[{lang_code}] Error on '{key}': {e}")
        
        # Process empty keys
        for key in empty_keys:
            if key not in en_flat:
                continue
            en_text = en_flat[key]
            try:
                result = translator.translate(en_text)
                if result and not is_placeholder(result):
                    locale_flat[key] = result
                    translated_count += 1
                time.sleep(0.05)  # Rate limit
            except Exception as e:
                print(f"[{lang_code}] Error on '{key}': {e}")
        
        # Save file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(unflatten(locale_flat), f, ensure_ascii=False, indent=2)
        
        print(f"[{lang_code}] ✓ Complete: {translated_count} keys translated")
    
    return True

def main():
    print("=" * 70)
    print("PARALLEL TRANSLATION OF MISSING/EMPTY KEYS")
    print("=" * 70)
    
    # Load reference
    with open(EN_FILE, 'r', encoding='utf-8') as f:
        en_data = json.load(f)
    en_flat = flatten(en_data)
    print(f"Loaded {len(en_flat)} reference keys")
    
    # Load audit
    audit_file = LOCALE_DIR / 'comprehensive_audit_report.json'
    with open(audit_file, 'r', encoding='utf-8') as f:
        audit = json.load(f)
    
    # Get languages that need work
    langs_to_process = []
    for lang_code in ALL_LANGS:
        lang_audit = audit['per_language'].get(lang_code, {})
        if lang_audit.get('missing_keys') or lang_audit.get('empty_keys'):
            langs_to_process.append(lang_code)
    
    print(f"Languages needing translation: {len(langs_to_process)}")
    print(f"Languages: {', '.join(langs_to_process)}")
    
    # Split into batches for parallel processing
    num_workers = 5  # 5 parallel workers
    batch_size = (len(langs_to_process) + num_workers - 1) // num_workers
    batches = []
    for i in range(0, len(langs_to_process), batch_size):
        batches.append(langs_to_process[i:i+batch_size])
    
    print(f"\nSpawning {len(batches)} parallel workers...")
    for i, batch in enumerate(batches):
        print(f"  Worker {i+1}: {batch}")
    
    # Run batches in parallel
    processes = []
    for batch in batches:
        p = multiprocessing.Process(
            target=translate_language_batch,
            args=(batch, en_flat, audit, 0)
        )
        processes.append(p)
        p.start()
        time.sleep(2)  # Stagger starts to avoid rate limit spikes
    
    # Wait for all to complete
    for p in processes:
        p.join()
    
    print("\n" + "=" * 70)
    print("ALL TRANSLATIONS COMPLETE")
    print("=" * 70)

if __name__ == '__main__':
    main()
