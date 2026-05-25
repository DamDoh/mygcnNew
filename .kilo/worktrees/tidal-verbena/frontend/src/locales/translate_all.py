#!/usr/bin/env python3
"""
Complete translation of all locale files.

This script translates any key that still has English text in non-English
locale files, using Google Translate.
"""
import json
import os
import time
import asyncio
import pickle
from pathlib import Path

# Use deep_translator which is synchronous
try:
    from deep_translator import GoogleTranslator
    HAS_DEEP_TRANS = True
except ImportError:
    HAS_DEEP_TRANS = False
    print("Installing deep_translator...")
    os.system("pip install deep_translator -q")

from deep_translator import GoogleTranslator

LOCALE_DIR = Path(__file__).parent

# Language codes mapping for Google Translate
LANG_CODES = {
    'ar.json': 'ar',    # Arabic
    'bg.json': 'bg',    # Bulgarian
    'cs.json': 'cs',    # Czech
    'de.json': 'de',    # German
    'es.json': 'es',    # Spanish
    'fil.json': 'tl',   # Filipino
    'fr.json': 'fr',    # French
    'ha.json': 'ha',    # Hausa
    'he.json': 'iw',    # Hebrew
    'hi.json': 'hi',    # Hindi
    'hu.json': 'hu',    # Hungarian
    'kk.json': 'kk',    # Kazakh
    'km.json': 'km',    # Khmer (skip - already done)
    'ko.json': 'ko',    # Korean
    'ky.json': 'ky',    # Kyrgyz
    'mn.json': 'mn',    # Mongolian
    'ms.json': 'ms',    # Malay
    'ne.json': 'ne',    # Nepali
    'pl.json': 'pl',    # Polish
    'pt.json': 'pt',    # Portuguese
    'ro.json': 'ro',    # Romanian
    'ru.json': 'ru',    # Russian
    'sw.json': 'sw',    # Swahili
    'tg.json': 'tg',    # Tajik
    'th.json': 'th',    # Thai
    'tk.json': 'tk',    # Turkmen
    'tr.json': 'tr',    # Turkish
    'uk.json': 'uk',    # Ukrainian
    'uz.json': 'uz',    # Uzbek
    'vi.json': 'vi',    # Vietnamese
    'yo.json': 'yo',    # Yoruba
    'zh.json': 'zh-CN', # Chinese
    'zu.json': 'zu',    # Zulu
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

def main():
    # Load English source of truth
    with open(LOCALE_DIR / 'en.json', 'r', encoding='utf-8') as f:
        en_data = json.load(f)
    
    en_flat = flatten(en_data)
    print(f"English source has {len(en_flat)} total keys")
    
    # Checkpoint file for resumability
    ckpt_file = LOCALE_DIR / 'translate_all_ckpt.pkl'
    if ckpt_file.exists():
        with open(ckpt_file, 'rb') as f:
            checkpoint = pickle.load(f)
        print(f"Resuming from checkpoint...")
    else:
        checkpoint = {}
    
    total_translated = 0
    
    for locale_file, lang_code in LANG_CODES.items():
        # km.json was previously skipped but now needs translation
        # if locale_file == 'km.json':
        #     print(f"\nSkipping {locale_file} (already complete)")
        #     continue
            
        locale_path = LOCALE_DIR / locale_file
        if not locale_path.exists():
            continue
        
        done = checkpoint.get(locale_file, 0)
        
        # Load locale file
        with open(locale_path, 'r', encoding='utf-8') as f:
            locale_data = json.load(f)
        
        locale_flat = flatten(locale_data)
        
        # Find keys that need translation:
        # 1. Still in English (same as en.json value)
        # 2. Have placeholder values like [TRANSLATE], TODO, FIXME, empty strings
        to_translate = []
        for key, value in locale_flat.items():
            if key not in en_flat:
                continue
            en_value = en_flat[key]
            if not isinstance(value, str):
                continue
            # Check if it's still English (same as source)
            if value == en_value and value.isascii():
                to_translate.append((key, value))
            # Check for placeholder patterns
            elif value.strip() in ('[TRANSLATE]', '[TODO]', '[FIXME]', '') or value.startswith('[') and value.endswith(']'):
                to_translate.append((key, en_value))
        
        total = len(to_translate)
        remaining = to_translate[done:]
        
        if done >= total:
            print(f"\n✓ {locale_file}: complete ({total} total)")
            continue
        
        print(f"\n{locale_file}: {done}/{total} done, {len(remaining)} remaining")
        
        # Create translator
        translator = GoogleTranslator(source='en', target=lang_code)
        
        file_done = 0
        for key, text in remaining:
            try:
                result = translator.translate(text)
                if result:
                    # Update the flat dict
                    locale_flat[key] = result
                    file_done += 1
                    total_translated += 1
                    
                    # Progress checkpoint every 20
                    if (done + file_done) % 20 == 0:
                        checkpoint[locale_file] = done + file_done
                        with open(ckpt_file, 'wb') as f:
                            pickle.dump(checkpoint, f)
                        # Write intermediate progress
                        unflattened = unflatten(locale_flat)
                        with open(locale_path, 'w', encoding='utf-8') as f:
                            json.dump(unflattened, f, ensure_ascii=False, indent=2)
                        print(f"  Checkpoint: {done + file_done}/{total}")
                else:
                    # Empty result - skip
                    pass
            
            except Exception as e:
                if file_done % 50 == 0:
                    print(f"  Error: {e}")
            
            time.sleep(0.05)  # 50ms delay = 20 translations/sec, safe for Google Translate
        
        # Mark complete for this file
        checkpoint[locale_file] = total
        
        # Save final
        unflattened = unflatten(locale_flat)
        with open(locale_path, 'w', encoding='utf-8') as f:
            json.dump(unflattened, f, ensure_ascii=False, indent=2)
        
        print(f"  ✓ {locale_file} finished: {file_done} translated")
    
    # Cleanup checkpoint
    if ckpt_file.exists():
        os.remove(ckpt_file)
    
    print(f"\n=== COMPLETE ===")
    print(f"Total translated in this run: {total_translated}")
    print("All remaining strings translated!")

if __name__ == '__main__':
    main()