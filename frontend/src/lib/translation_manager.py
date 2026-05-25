"""
GCN Translation Management Script
Helps manage and complete internationalization translations
"""
import json
import os
from typing import Dict, List, Set, Any
from pathlib import Path


class TranslationManager:
    """Manages translation files and identifies missing translations"""

    def __init__(self, locales_dir: str = "frontend/src/locales"):
        self.locales_dir = Path(locales_dir)
        self.source_locale = "en"
        self.target_locales = [
            'ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi',
            'hu', 'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt',
            'ro', 'ru', 'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi',
            'yo', 'zh', 'zu'
        ]

    def load_locale(self, locale: str) -> Dict[str, Any]:
        """Load a locale file"""
        file_path = self.locales_dir / f"{locale}.json"
        if not file_path.exists():
            return {}

        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save_locale(self, locale: str, data: Dict[str, Any]):
        """Save a locale file"""
        file_path = self.locales_dir / f"{locale}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_all_keys(self, data: Dict[str, Any], prefix: str = "") -> Set[str]:
        """Recursively get all translation keys from a nested dict"""
        keys = set()

        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                keys.update(self.get_all_keys(value, full_key))
            else:
                keys.add(full_key)

        return keys

    def find_missing_translations(self) -> Dict[str, List[str]]:
        """Find missing translations for each target locale"""
        source_data = self.load_locale(self.source_locale)
        source_keys = self.get_all_keys(source_data)

        missing = {}

        for locale in self.target_locales:
            locale_data = self.load_locale(locale)
            locale_keys = self.get_all_keys(locale_data)

            missing_keys = source_keys - locale_keys
            missing[locale] = sorted(list(missing_keys))

        return missing

    def find_empty_translations(self) -> Dict[str, List[str]]:
        """Find empty translation values for each locale"""
        empty_translations = {}

        for locale in [self.source_locale] + self.target_locales:
            locale_data = self.load_locale(locale)
            empty_keys = self._find_empty_values(locale_data)
            if empty_keys:
                empty_translations[locale] = empty_keys

        return empty_translations

    def _find_empty_values(self, data: Dict[str, Any], prefix: str = "") -> List[str]:
        """Recursively find empty translation values"""
        empty_keys = []

        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                empty_keys.extend(self._find_empty_values(value, full_key))
            elif isinstance(value, str) and (value.strip() == "" or value == "{}"):
                empty_keys.append(full_key)

        return empty_keys

    def fill_missing_with_source(self, locale: str, dry_run: bool = True) -> Dict[str, Any]:
        """Fill missing translations with source (English) values"""
        source_data = self.load_locale(self.source_locale)
        locale_data = self.load_locale(locale)

        def merge_dicts(source: Dict[str, Any], target: Dict[str, Any]) -> Dict[str, Any]:
            """Recursively merge source into target, preserving target values"""
            result = target.copy()

            for key, value in source.items():
                if key not in result:
                    result[key] = value
                elif isinstance(value, dict) and isinstance(result[key], dict):
                    result[key] = merge_dicts(value, result[key])

            return result

        filled_data = merge_dicts(source_data, locale_data)

        if not dry_run:
            self.save_locale(locale, filled_data)
            print(f"Filled missing translations for {locale}")

        return filled_data

    def generate_translation_template(self, locale: str) -> str:
        """Generate a translation template for a specific locale"""
        source_data = self.load_locale(self.source_locale)
        locale_data = self.load_locale(locale)

        template_lines = [f"# Translation Template for {locale}"]
        template_lines.append("# Copy English values and translate to target language")
        template_lines.append("")

        def process_dict(data: Dict[str, Any], target_data: Dict[str, Any], prefix: str = ""):
            lines = []

            for key, value in data.items():
                full_key = f"{prefix}.{key}" if prefix else key

                if isinstance(value, dict):
                    lines.extend(process_dict(value, target_data.get(key, {}), full_key))
                else:
                    current_value = ""
                    if isinstance(target_data, dict) and key in target_data:
                        current_value = target_data[key]

                    lines.append(f'"{full_key}": "{current_value}",  # EN: "{value}"')

            return lines

        template_lines.extend(process_dict(source_data, locale_data))
        return "\n".join(template_lines)

    def get_translation_stats(self) -> Dict[str, Any]:
        """Get translation completion statistics"""
        source_data = self.load_locale(self.source_locale)
        source_keys = self.get_all_keys(source_data)

        stats = {
            "source_locale": self.source_locale,
            "total_keys": len(source_keys),
            "locales": {}
        }

        for locale in self.target_locales:
            locale_data = self.load_locale(locale)
            locale_keys = self.get_all_keys(locale_data)
            empty_keys = self._find_empty_values(locale_data)

            completion_rate = (len(locale_keys) / len(source_keys)) * 100 if source_keys else 0
            filled_rate = ((len(locale_keys) - len(empty_keys)) / len(source_keys)) * 100 if source_keys else 0

            stats["locales"][locale] = {
                "total_keys": len(locale_keys),
                "empty_keys": len(empty_keys),
                "completion_rate": round(completion_rate, 1),
                "filled_rate": round(filled_rate, 1),
                "missing_keys": len(source_keys - locale_keys)
            }

        return stats


# Utility functions for batch operations
def fill_all_missing_translations(dry_run: bool = True):
    """Fill all missing translations with English fallbacks"""
    manager = TranslationManager()

    for locale in manager.target_locales:
        print(f"Processing {locale}...")
        manager.fill_missing_with_source(locale, dry_run=dry_run)

    if dry_run:
        print("DRY RUN: No files modified. Set dry_run=False to apply changes.")
    else:
        print("All missing translations filled with English fallbacks.")


def generate_completion_report():
    """Generate a comprehensive translation completion report"""
    manager = TranslationManager()
    stats = manager.get_translation_stats()
    missing = manager.find_missing_translations()

    report = []
    report.append("# GCN Translation Completion Report")
    report.append(f"Generated: {json.dumps({'timestamp': '2026-05-14T03:31:04+00:00'}, indent=2)}")
    report.append("")
    report.append(f"## Overview")
    report.append(f"- Source Locale: {stats['source_locale']}")
    report.append(f"- Total Translation Keys: {stats['total_keys']}")
    report.append(f"- Target Locales: {len(stats['locales'])}")
    report.append("")

    # Summary table
    report.append("## Completion Summary")
    report.append("| Locale | Completion | Filled | Missing | Empty |")
    report.append("|--------|------------|--------|---------|-------|")

    for locale, locale_stats in stats["locales"].items():
        report.append(f"| {locale} | {locale_stats['completion_rate']}% | {locale_stats['filled_rate']}% | {locale_stats['missing_keys']} | {locale_stats['empty_keys']} |")

    report.append("")

    # Detailed missing keys
    total_missing = sum(len(keys) for keys in missing.values())
    report.append(f"## Missing Keys ({total_missing} total)")
    report.append("")

    for locale, keys in missing.items():
        if keys:
            report.append(f"### {locale} ({len(keys)} missing)")
            for key in keys[:10]:  # Show first 10
                report.append(f"- `{key}`")
            if len(keys) > 10:
                report.append(f"- ... and {len(keys) - 10} more")
            report.append("")

    return "\n".join(report)


if __name__ == "__main__":
    # Example usage
    manager = TranslationManager()

    # Get translation stats
    stats = manager.get_translation_stats()
    print(f"Total keys: {stats['total_keys']}")

    # Find missing translations
    missing = manager.find_missing_translations()
    total_missing = sum(len(keys) for keys in missing.values())
    print(f"Total missing translations: {total_missing}")

    # Generate report
    report = generate_completion_report()
    print("Translation completion report generated")