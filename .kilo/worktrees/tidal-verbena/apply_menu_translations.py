import json
import os

def set_nested_value(obj, keys, value):
    """Set a nested value in obj using a list of keys, only if the key is missing."""
    current = obj
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        elif not isinstance(current[key], dict):
            # Overwrite with dict if needed (shouldn't happen in our case)
            current[key] = {}
        current = current[key]
    last_key = keys[-1]
    if last_key not in current:
        current[last_key] = value

def main():
    suggestions_path = 'frontend/src/locales/menu_translation_suggestions.json'
    locales_dir = 'frontend/src/locales'
    
    with open(suggestions_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    suggestions = data['suggestions']
    
    for lang, keys in suggestions.items():
        lang_file = os.path.join(locales_dir, f'{lang}.json')
        if not os.path.exists(lang_file):
            print(f"Warning: Language file {lang_file} does not exist.")
            continue
        
        with open(lang_file, 'r', encoding='utf-8') as f:
            lang_data = json.load(f)
        
        for key, info in keys.items():
            # Convert dot notation to nested dict and set if missing
            keys_list = key.split('.')
            set_nested_value(lang_data, keys_list, info['suggested_translation'])
        
        # Write back the lang_data
        with open(lang_file, 'w', encoding='utf-8') as f:
            json.dump(lang_data, f, ensure_ascii=False, indent=2)
        
        print(f"Updated {lang_file}")

if __name__ == '__main__':
    main()