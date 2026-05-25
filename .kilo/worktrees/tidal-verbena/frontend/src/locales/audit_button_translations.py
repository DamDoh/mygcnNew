#!/usr/bin/env python3
"""Comprehensive Button Translation Audit"""
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

LOCALES_DIR = Path(".")
EN_FILE = LOCALES_DIR / "en.json"
LANGUAGE_CODES = ["ar", "bg", "cs", "de", "es", "fil", "fr", "ha", "he", "hi", "hu", "kk", "km", "ko", "ky", "mn", "ms", "ne", "pl", "pt", "ro", "ru", "sw", "tg", "th", "tk", "tr", "uk", "uz", "vi", "yo", "zh", "zu"]

BUTTON_KEY_PATTERNS = [
    "button", "btn", "share", "copy", "paste", "upload", "download", "save", "delete", "edit", "create", "add", "remove", "cancel", "submit", "send", "search", "filter", "sort", "toggle", "switch", "open", "close", "show", "hide", "expand", "collapse", "next", "previous", "back", "forward", "up", "down", "left", "right", "plus", "minus", "zoom", "play", "pause", "stop", "record", "like", "dislike", "follow", "unfollow", "friend", "unfriend", "block", "unblock", "report", "flag", "mark", "star", "bookmark", "pin", "unpin", "lock", "unlock", "hide", "unhide", "mute", "unmute", "subscribe", "unsubscribe", "login", "logout", "signin", "signup", "register", "profile", "settings", "help", "support", "feedback", "contact", "about", "terms", "privacy", "cookie", "language", "theme", "dark", "light", "system"
]

def load_json(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None

def flatten_dict(d, parent_key='', sep='.'):
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, str(v)))
    return dict(items)

def is_button_key(key, value):
    key_lower = key.lower()
    # Check if key contains button-related patterns
    for pattern in BUTTON_KEY_PATTERNS:
        if pattern in key_lower:
            return True
    # Also check if it's a short, title-like value that could be a button
    if len(value) < 30 and value.istitle():
        return True
    return False

def extract_button_items(data):
    flat = flatten_dict(data)
    return {k: v for k, v in flat.items() if is_button_key(k, v)}

def audit_language(lang_code, en_button_items):
    lang_file = LOCALES_DIR / f"{lang_code}.json"
    if not lang_file.exists():
        return {"error": f"File not found: {lang_file}"}
    
    lang_data = load_json(lang_file)
    if lang_data is None:
        return {"error": f"Failed to load {lang_file}"}
    
    lang_flat = flatten_dict(lang_data)
    
    results = {
        "language": lang_code,
        "total_button_keys": len(en_button_items),
        "missing_keys": [],
        "empty_translations": [],
        "english_fallback": [],
        "translated": []
    }
    
    for key, en_value in en_button_items.items():
        if key not in lang_flat:
            results["missing_keys"].append({"key": key, "en_text": en_value})
        else:
            lang_value = lang_flat[key]
            if not lang_value or lang_value.strip() == "":
                results["empty_translations"].append({"key": key, "en_text": en_value, "lang_text": lang_value})
            elif lang_value.lower() == en_value.lower():
                results["english_fallback"].append({"key": key, "en_text": en_value, "lang_text": lang_value})
            else:
                results["translated"].append({"key": key, "en_text": en_value, "lang_text": lang_value})
    
    results["completion_rate"] = (len(results["translated"]) / len(en_button_items)) * 100 if en_button_items else 0
    return results

def generate_report(audit_results, en_button_items):
    report = {
        "audit_summary": {
            "total_languages_audited": len(audit_results),
            "reference_source": "en.json",
            "total_button_keys_audited": len(en_button_items),
            "audit_timestamp": str(datetime.now())
        },
        "per_language": audit_results,
        "missing_keys_summary": [],
        "english_fallback_summary": [],
        "recommendations": []
    }
    
    all_missing = defaultdict(list)
    for lang_result in audit_results:
        for missing in lang_result.get("missing_keys", []):
            all_missing[missing["key"]].append(lang_result["language"])
    
    report["missing_keys_summary"] = [
        {"key": key, "en_text": en_button_items.get(key, ""), "missing_in_languages": langs, "count": len(langs)}
        for key, langs in sorted(all_missing.items(), key=lambda x: len(x[1]), reverse=True)
    ]
    
    all_fallbacks = defaultdict(list)
    for lang_result in audit_results:
        for fallback in lang_result.get("english_fallback", []):
            all_fallbacks[fallback["key"]].append(lang_result["language"])
    
    report["english_fallback_summary"] = [
        {"key": key, "en_text": en_button_items.get(key, ""), "languages_with_fallback": langs, "count": len(langs)}
        for key, langs in sorted(all_fallbacks.items(), key=lambda x: len(x[1]), reverse=True)
    ]
    
    if all_missing:
        report["recommendations"].append(
            f"⚠️  Found {len(all_missing)} button keys missing in one or more languages. "
            f"Priority: {len([k for k, v in all_missing.items() if len(v) > 10])} keys missing in >10 languages"
        )
    
    if all_fallbacks:
        report["recommendations"].append(
            f"⚠️  Found {len(all_fallbacks)} button keys using English fallback. "
            f"These should be properly translated."
        )
    
    lang_completion = [(r["language"], r["completion_rate"]) for r in audit_results]
    lang_completion.sort(key=lambda x: x[1])
    if lang_completion and lang_completion[0][1] < 100:
        report["recommendations"].append(
            f"📊 Languages needing attention: {', '.join([l for l, r in lang_completion[:5] if r < 100])}"
        )
    
    return report

def generate_markdown_report(report, en_button_items):
    lines = []
    lines.append("# Button Translation Audit Report")
    lines.append("")
    lines.append(f"**Date:** {report['audit_summary']['audit_timestamp']}")
    lines.append(f"**Reference Source:** `{report['audit_summary']['reference_source']}`")
    lines.append(f"**Total Button Keys Audited:** {report['audit_summary']['total_button_keys_audited']:,}")
    lines.append(f"**Languages Audited:** {report['audit_summary']['total_languages_audited']}")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 📊 Per-Language Summary")
    lines.append("")
    lines.append("| Language | Completion | Missing | English Fallback | Status |")
    lines.append("|----------|------------|---------|-----------------|--------|")
    
    for lang_data in report["per_language"]:
        lang = lang_data["language"]
        rate = lang_data["completion_rate"]
        missing = len(lang_data.get("missing_keys", []))
        fallback = len(lang_data.get("english_fallback", []))
        status = "✅ Complete" if rate == 100 and missing == 0 else "⚠️ Needs Work"
        lines.append(f"| {lang.upper()} | {rate:.1f}% | {missing} | {fallback} | {status} |")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    if report["missing_keys_summary"]:
        lines.append("## 🔴 Missing Translations (Across All Languages)")
        lines.append("")
        lines.append("Button keys that are missing in one or more languages:")
        lines.append("")
        lines.append("| Button Key | English Text | Missing In (Count) |")
        lines.append("|------------|--------------|-------------------|")
        for item in report["missing_keys_summary"][:30]:
            langs_str = ", ".join(item["missing_in_languages"][:10])
            if len(item["missing_in_languages"]) > 10:
                langs_str += f" +{len(item['missing_in_languages']) - 10} more"
            lines.append(f"| `{item['key']}` | {item['en_text']} | {len(item['missing_in_languages'])}: {langs_str} |")
        lines.append("")
    
    if report["english_fallback_summary"]:
        lines.append("## ⚠️ English Fallbacks (Not Translated)")
        lines.append("")
        lines.append("Button keys that are still in English (should be translated):")
        lines.append("")
        lines.append("| Button Key | English Text | Languages Using Fallback |")
        lines.append("|------------|--------------|------------------------|")
        for item in report["english_fallback_summary"][:30]:
            langs_str = ", ".join(item["languages_with_fallback"][:10])
            if len(item["languages_with_fallback"]) > 10:
                langs_str += f" +{len(item['languages_with_fallback']) - 10} more"
            lines.append(f"| `{item['key']}` | {item['en_text']} | {len(item['languages_with_fallback'])}: {langs_str} |")
        lines.append("")
    
    if report["recommendations"]:
        lines.append("## 💡 Recommendations")
        lines.append("")
        for rec in report["recommendations"]:
            lines.append(f"- {rec}")
        lines.append("")
    
    lines.append("## 📋 Detailed Per-Language Breakdown")
    lines.append("")
    for lang_data in report["per_language"]:
        lang = lang_data["language"]
        rate = lang_data["completion_rate"]
        lines.append(f"### {lang.upper()} - {rate:.1f}% Complete")
        lines.append("")
        
        if lang_data.get("missing_keys"):
            lines.append("**Missing translations:**")
            for item in lang_data["missing_keys"][:10]:
                lines.append(f"- `{item['key']}`: \"{item['en_text']}\"")
            if len(lang_data["missing_keys"]) > 10:
                lines.append(f"  ... and {len(lang_data['missing_keys']) - 10} more")
            lines.append("")
        
        if lang_data.get("english_fallback"):
            lines.append("**English fallbacks:**")
            for item in lang_data["english_fallback"][:10]:
                lines.append(f"- `{item['key']}`: \"{item['en_text']}\"")
            if len(lang_data["english_fallback"]) > 10:
                lines.append(f"  ... and {len(lang_data['english_fallback']) - 10} more")
            lines.append("")
        
        lines.append("---")
        lines.append("")
    
    return "\n".join(lines)

def main():
    print("=" * 80)
    print("COMPREHENSIVE BUTTON TRANSLATION AUDIT")
    print("=" * 80)
    print(f"\n📁 Loading reference file: {EN_FILE}")
    
    en_data = load_json(EN_FILE)
    if en_data is None:
        print("❌ Failed to load en.json")
        sys.exit(1)
    
    print(f"✅ Loaded en.json with {len(en_data)} top-level sections")
    
    en_button_items = extract_button_items(en_data)
    print(f"✅ Identified {len(en_button_items)} button translation keys")
    
    print("\n📋 Sample button keys found:")
    for i, (k, v) in enumerate(list(en_button_items.items())[:15]):
        print(f"   {k}: {v}")
    if len(en_button_items) > 15:
        print(f"   ... and {len(en_button_items) - 15} more")
    
    print(f"\n🌍 Auditing {len(LANGUAGE_CODES)} language files...")
    audit_results = []
    
    for i, lang in enumerate(LANGUAGE_CODES, 1):
        print(f"   [{i:2d}/{len(LANGUAGE_CODES)}] Auditing {lang}...", end="", flush=True)
        result = audit_language(lang, en_button_items)
        audit_results.append(result)
        
        missing = len(result.get("missing_keys", []))
        fallback = len(result.get("english_fallback", []))
        print(f" ✅ {result['completion_rate']:.1f}% ({missing} missing, {fallback} fallback)")
    
    print("\n📊 Generating comprehensive report...")
    report = generate_report(audit_results, en_button_items)
    
    report_file = LOCALES_DIR / "button_audit_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"✅ Saved JSON report: {report_file}")
    
    md_report = generate_markdown_report(report, en_button_items)
    md_file = LOCALES_DIR / "BUTTON_AUDIT_COMPLETE_REPORT.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_report)
    print(f"✅ Saved Markdown report: {md_file}")
    
    print("\n" + "=" * 80)
    print("AUDIT COMPLETE - SUMMARY")
    print("=" * 80)
    print(f"Total button keys audited: {len(en_button_items)}")
    print(f"Languages audited: {len(audit_results)}")
    
    total_missing = sum(len(r.get("missing_keys", [])) for r in audit_results)
    total_fallback = sum(len(r.get("english_fallback", [])) for r in audit_results)
    print(f"Total missing translations: {total_missing}")
    print(f"Total English fallbacks: {total_fallback}")
    
    lang_completion = [(r["language"], r["completion_rate"]) for r in audit_results]
    lang_completion.sort(key=lambda x: x[1])
    print("\n🔴 Languages with <100% completion:")
    for lang, rate in lang_completion:
        if rate < 100:
            missing = len(audit_results[LANGUAGE_CODES.index(lang)]["missing_keys"])
            print(f"   {lang}: {rate:.1f}% ({missing} missing)")
    
    print("\n📁 Reports generated:")
    print(f"   - {report_file.name}")
    print(f"   - {md_file.name}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())