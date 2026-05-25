#!/usr/bin/env python3
"""Comprehensive audit of locale files against en.json reference."""
import json
import re
from pathlib import Path

LOCALES_DIR = Path('/app/frontend/src/locales')
REFERENCE_FILE = LOCALES_DIR / "en.json"

# Common ISO 639-1/2 language codes (2-3 letters)
KNOWN_LANG_CODES = {
    'ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi', 'hu',
    'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt', 'ro', 'ru',
    'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi', 'yo', 'zh', 'zu',
    'en', 'it', 'nl', 'sv', 'da', 'no', 'fi', 'ja', 'ka', 'lt', 'lv',
    'et', 'sk', 'sl', 'hr', 'sq', 'mk', 'bg', 'el', 'ru', 'uk', 'be',
    'sr', 'bs', 'mt', 'ga', 'cy', 'gd', 'is', 'fo', 'tr', 'az', 'uz',
    'kk', 'ky', 'tg', 'tk', 'mn', 'ne', 'bn', 'gu', 'kn', 'ml', 'mr',
    'pa', 'si', 'ta', 'te', 'ur', 'fa', 'ps', 'am', 'tzm', 'ckb', 'ar',
    'he', 'ur', 'hi', 'bn', 'ta', 'te', 'mr', 'gu', 'kn', 'ml', 'pa',
    'si', 'ne', 'dz', 'km', 'lo', 'my', 'th', 'vi', 'id', 'ms', 'fil',
    'ko', 'zh', 'ja', 'mn', 'hu', 'pl', 'cs', 'sk', 'sl', 'hr', 'sr',
    'bg', 'ro', 'el', 'et', 'lv', 'lt', 'mk', 'az', 'ka', 'hy', 'fa',
    'ur', 'ps', 'tg', 'tk', 'kk', 'ky', 'uz', 'mn', 'ne', 'dz', 'km'
}

PLACEHOLDER_PATTERNS = [
    r'^TODO.*',
    r'^FIXME.*',
    r'^Translate.*',
    r'^Translat.*',
    r'^[Tt]ranslate me.*',
    r'^[Nn]eeds translation.*',
    r'^[Mm]issing.*',
    r'^[Uu]ntranslated.*',
    r'^.{0,5}$',
    r'^[\s\W]*$',
    r'^"+"$',
    r'^<.*>\s*$',
    r'^#.*$',
    r'^\(\s*\)$',
    r'^\[\s*\]$',
    r'^\{\s*\}$',
]

def flatten_json(nested_dict, parent_key='', sep='.'):
    items = []
    if isinstance(nested_dict, dict):
        for k, v in nested_dict.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(flatten_json(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Lists are rare in translation files but handle them
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        items.extend(flatten_json(item, f"{new_key}[{i}]", sep=sep).items())
                    else:
                        items.append((f"{new_key}[{i}]", item))
            else:
                items.append((new_key, v))
    return dict(items)

def is_placeholder(value):
    if value is None:
        return True
    value_str = str(value).strip()
    if not value_str:
        return True
    for pattern in PLACEHOLDER_PATTERNS:
        if re.match(pattern, value_str):
            return True
    return False

def load_json_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None

def get_language_files():
    files = []
    for f in LOCALES_DIR.iterdir():
        if not (f.is_file() and f.suffix == '.json'):
            continue
        if f.name == 'en.json':
            continue
        # Skip report/audit files
        skip_prefixes = ('missing_', 'audit_', 'translation_', 'untranslated_',
                         'locale_audit', 'comprehensive_audit', 'propagate_',
                         'add_', 'find_', 'translate_', 'extract_', 'finish_',
                         'fix_', 'remove_', 'retry_', 'worker_')
        if f.name.startswith(skip_prefixes):
            continue
        # Only include known language codes
        stem = f.stem
        if stem not in KNOWN_LANG_CODES:
            print(f"  WARNING: Skipping unknown language code: {stem}")
            continue
        files.append(f)
    return sorted(files)

def audit_language_file(lang_code, ref_keys, ref_flat):
    filepath = LOCALES_DIR / f"{lang_code}.json"
    if not filepath.exists():
        return {
            "status": "missing_file",
            "missing_keys": sorted(list(ref_keys)),
            "empty_keys": [],
            "orphaned_keys": [],
            "total_missing": len(ref_keys),
            "keys_present": 0,
            "keys_total": len(ref_keys),
            "extra_keys": 0
        }
    lang_data = load_json_file(filepath)
    if lang_data is None:
        return {
            "status": "error",
            "missing_keys": sorted(list(ref_keys)),
            "empty_keys": [],
            "orphaned_keys": [],
            "total_missing": len(ref_keys),
            "keys_present": 0,
            "keys_total": len(ref_keys),
            "extra_keys": 0
        }
    if not isinstance(lang_data, dict):
        print(f"  WARNING: {lang_code}.json is not a dict, it's a {type(lang_data).__name__}")
        return {
            "status": "error",
            "missing_keys": sorted(list(ref_keys)),
            "empty_keys": [],
            "orphaned_keys": [],
            "total_missing": len(ref_keys),
            "keys_present": 0,
            "keys_total": len(ref_keys),
            "extra_keys": 0
        }
    lang_flat = flatten_json(lang_data)
    lang_keys = set(lang_flat.keys())
    ref_keys_set = set(ref_keys)
    missing_keys = sorted(ref_keys_set - lang_keys)
    empty_keys = [k for k, v in lang_flat.items() if is_placeholder(v)]
    orphaned_keys = sorted(lang_keys - ref_keys_set)
    extra_keys_count = len(lang_keys) - len(ref_keys_set)
    total_issues = len(missing_keys) + len(empty_keys)
    return {
        "status": "audited",
        "missing_keys": missing_keys,
        "empty_keys": empty_keys,
        "orphaned_keys": orphaned_keys,
        "total_missing": total_issues,
        "keys_present": len(lang_keys),
        "keys_total": len(ref_keys_set),
        "extra_keys": extra_keys_count
    }

def main():
    print("=" * 70)
    print("LOCALE FILES COMPREHENSIVE AUDIT")
    print("=" * 70)
    print(f"\nReference file: {REFERENCE_FILE}")
    print("\nLoading reference en.json...")
    ref_data = load_json_file(REFERENCE_FILE)
    if ref_data is None:
        print("ERROR: Could not load reference file!")
        return
    if not isinstance(ref_data, dict):
        print("ERROR: en.json is not a dictionary!")
        return
    ref_flat = flatten_json(ref_data)
    ref_keys = set(ref_flat.keys())
    print(f"Total reference keys: {len(ref_keys)}")
    lang_files = get_language_files()
    print(f"\nLanguages to audit: {len(lang_files)}")
    for f in lang_files:
        print(f"  - {f.stem}")
    print("\n" + "=" * 70)
    print("AUDIT RESULTS")
    print("=" * 70)
    results = {}
    total_all_missing = 0
    total_all_empty = 0
    total_all_orphaned = 0
    for lang_file in lang_files:
        lang_code = lang_file.stem
        print(f"\nAuditing {lang_code}...")
        audit = audit_language_file(lang_code, ref_keys, ref_flat)
        results[lang_code] = audit
        missing_count = len(audit['missing_keys'])
        empty_count = len(audit['empty_keys'])
        orphaned_count = len(audit['orphaned_keys'])
        total = audit['total_missing']
        total_all_missing += missing_count
        total_all_empty += empty_count
        total_all_orphaned += orphaned_count
        print(f"  Status: {audit['status']}")
        print(f"  Keys present: {audit.get('keys_present', 0)}/{audit.get('keys_total', len(ref_keys))}")
        print(f"  Missing keys: {missing_count}")
        print(f"  Empty/placeholder keys: {empty_count}")
        print(f"  Orphaned keys (not in en.json): {orphaned_count}")
        print(f"  Extra keys (total diff): {audit.get('extra_keys', 0)}")
        print(f"  Total issues: {total}")
        if missing_count > 0:
            print(f"  Sample missing keys (first 10):")
            for key in audit['missing_keys'][:10]:
                print(f"    - {key}")
            if len(audit['missing_keys']) > 10:
                print(f"    ... and {len(audit['missing_keys']) - 10} more")
        if empty_count > 0:
            print(f"  Sample empty/placeholder keys (first 5):")
            for key in audit['empty_keys'][:5]:
                print(f"    - {key}")
            if len(audit['empty_keys']) > 5:
                print(f"    ... and {len(audit['empty_keys']) - 5} more")
        if orphaned_count > 0:
            print(f"  Sample orphaned keys (first 5):")
            for key in audit['orphaned_keys'][:5]:
                print(f"    + {key}")
            if len(audit['orphaned_keys']) > 5:
                print(f"    ... and {len(audit['orphaned_keys']) - 5} more")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    sorted_results = sorted(results.items(), key=lambda x: x[1]['total_missing'], reverse=True)
    print(f"\n{'Language':<12} {'Present':>10} {'Missing':>10} {'Empty':>10} {'Orphaned':>10} {'Total':>10}")
    print("-" * 70)
    for lang_code, audit in sorted_results:
        present = audit.get('keys_present', 0)
        missing = len(audit['missing_keys'])
        empty = len(audit['empty_keys'])
        orphaned = len(audit['orphaned_keys'])
        total = audit['total_missing']
        print(f"{lang_code:<12} {present:>10} {missing:>10} {empty:>10} {orphaned:>10} {total:>10}")
    print(f"\nAggregate stats:")
    print(f"  Total missing keys across all languages: {total_all_missing}")
    print(f"  Total empty/placeholder keys: {total_all_empty}")
    print(f"  Total orphaned keys: {total_all_orphaned}")
    output = {
        "generated_at": "2026-04-29T02:00:00.000Z",
        "source_of_truth": "en.json",
        "total_keys_in_en": len(ref_keys),
        "languages_audited": len(results),
        "aggregate": {
            "total_missing": total_all_missing,
            "total_empty": total_all_empty,
            "total_orphaned": total_all_orphaned
        },
        "per_language": results
    }
    report_path = LOCALES_DIR / "comprehensive_audit_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nDetailed JSON report saved to: {report_path}")
    print("\nAudit complete!")

if __name__ == '__main__':
    main()
