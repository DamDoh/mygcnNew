#!/usr/bin/env python3
"""
GCN Translation Filler Script
Fills critical missing translations for key languages
"""
import json
from pathlib import Path

def fill_critical_translations():
    """Fill critical missing translations for key languages"""

    locales_dir = Path("src/locales")

    # Critical common translations that should be filled
    critical_translations = {
        "common": {
            "save": {
                "es": "Guardar",
                "fr": "Sauvegarder",
                "de": "Speichern",
                "zh": "保存",
                "ar": "حفظ",
                "hi": "सेव करें",
                "pt": "Salvar",
                "ru": "Сохранить",
                "ja": "保存"
            },
            "cancel": {
                "es": "Cancelar",
                "fr": "Annuler",
                "de": "Abbrechen",
                "zh": "取消",
                "ar": "إلغاء",
                "hi": "रद्द करें",
                "pt": "Cancelar",
                "ru": "Отмена",
                "ja": "キャンセル"
            },
            "delete": {
                "es": "Eliminar",
                "fr": "Supprimer",
                "de": "Löschen",
                "zh": "删除",
                "ar": "حذف",
                "hi": "हटाएं",
                "pt": "Excluir",
                "ru": "Удалить",
                "ja": "削除"
            },
            "edit": {
                "es": "Editar",
                "fr": "Modifier",
                "de": "Bearbeiten",
                "zh": "编辑",
                "ar": "تحرير",
                "hi": "संपादित करें",
                "pt": "Editar",
                "ru": "Редактировать",
                "ja": "編集"
            },
            "loading": {
                "es": "Cargando...",
                "fr": "Chargement...",
                "de": "Laden...",
                "zh": "加载中...",
                "ar": "جارٍ التحميل...",
                "hi": "लोड हो रहा है...",
                "pt": "Carregando...",
                "ru": "Загрузка...",
                "ja": "読み込み中..."
            }
        },
        "auth": {
            "login": {
                "es": "Iniciar sesión",
                "fr": "Se connecter",
                "de": "Anmelden",
                "zh": "登录",
                "ar": "تسجيل الدخول",
                "hi": "लॉग इन",
                "pt": "Entrar",
                "ru": "Войти",
                "ja": "ログイン"
            },
            "register": {
                "es": "Registrarse",
                "fr": "S'inscrire",
                "de": "Registrieren",
                "zh": "注册",
                "ar": "التسجيل",
                "hi": "पंजीकरण",
                "pt": "Registrar",
                "ru": "Регистрация",
                "ja": "登録"
            }
        },
        "nav": {
            "home": {
                "es": "Inicio",
                "fr": "Accueil",
                "de": "Startseite",
                "zh": "首页",
                "ar": "الرئيسية",
                "hi": "होम",
                "pt": "Início",
                "ru": "Главная",
                "ja": "ホーム"
            },
            "profile": {
                "es": "Perfil",
                "fr": "Profil",
                "de": "Profil",
                "zh": "个人资料",
                "ar": "الملف الشخصي",
                "hi": "प्रोफ़ाइल",
                "pt": "Perfil",
                "ru": "Профиль",
                "ja": "プロフィール"
            }
        }
    }

    # Fill translations for key languages
    key_languages = ['es', 'fr', 'de', 'zh', 'ar', 'hi', 'pt', 'ru', 'ja']

    for lang in key_languages:
        locale_file = locales_dir / f"{lang}.json"

        if not locale_file.exists():
            print(f"Skipping {lang} - file not found")
            continue

        with open(locale_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Fill critical translations
        updated = False
        for section, translations in critical_translations.items():
            if section not in data:
                data[section] = {}

            for key, lang_translations in translations.items():
                if key not in data[section] or data[section][key].strip() == "":
                    if lang in lang_translations:
                        data[section][key] = lang_translations[lang]
                        updated = True

        if updated:
            with open(locale_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Updated critical translations for {lang}")
        else:
            print(f"No updates needed for {lang}")

if __name__ == "__main__":
    fill_critical_translations()
    print("Critical translation filling completed!")