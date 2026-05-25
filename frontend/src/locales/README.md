# GCN Translation File Documentation

This document describes the structure and conventions used in the translation files in `frontend/src/locales/`.

## Source of Truth

The [`en.json`](en.json) file is the **authoritative source** for all English translations. When adding new features:
1. **ALWAYS add translation keys to `en.json` first**
2. Other locale files can then be updated with translations

## Current Status

**Last Updated:** 2026-04-29  
**Reference Keys:** 3,402  
**Locale Files:** 33 (fully synchronized)  
**Coverage:** 100% - All languages have every key from en.json

### Complete Language List

| Code | Language | Status | Keys |
|------|----------|--------|------|
| ar | Arabic (RTL) | ✅ Complete | 3,402 |
| bg | Bulgarian | ✅ Complete | 3,402 |
| cs | Czech | ✅ Complete | 3,402 |
| de | German | ✅ Complete | 3,402 |
| es | Spanish | ✅ Complete | 3,402 |
| fil | Filipino | ✅ Complete | 3,402 |
| fr | French | ✅ Complete | 3,402 |
| ha | Hausa | ✅ Complete | 3,402 |
| he | Hebrew (RTL) | ✅ Complete | 3,402 |
| hi | Hindi | ✅ Complete | 3,402 |
| hu | Hungarian | ✅ Complete | 3,402 |
| kk | Kazakh | ✅ Complete | 3,402 |
| km | Khmer | ✅ Complete | 3,402 |
| ko | Korean | ✅ Complete | 3,402 |
| ky | Kyrgyz | ✅ Complete | 3,402 |
| mn | Mongolian | ✅ Complete | 3,402 |
| ms | Malay | ✅ Complete | 3,402 |
| ne | Nepali | ✅ Complete | 3,402 |
| pl | Polish | ✅ Complete | 3,402 |
| pt | Portuguese | ✅ Complete | 3,402 |
| ro | Romanian | ✅ Complete | 3,402 |
| ru | Russian | ✅ Complete | 3,402 |
| sw | Swahili | ✅ Complete | 3,402 |
| tg | Tajik | ✅ Complete | 3,402 |
| th | Thai | ✅ Complete | 3,402 |
| tk | Turkmen | ✅ Complete | 3,402 |
| tr | Turkish | ✅ Complete | 3,402 |
| uk | Ukrainian | ✅ Complete | 3,402 |
| uz | Uzbek | ✅ Complete | 3,402 |
| vi | Vietnamese | ✅ Complete | 3,402 |
| yo | Yoruba | ✅ Complete | 3,402 |
| zh | Chinese (Simplified) | ✅ Complete | 3,402 |
| zu | Zulu | ✅ Complete | 3,402 |

## Section Order

The `en.json` file maintains this order for consistency:

| # | Section | Purpose |
|---|---------|---------|
| 1 | `common` | Shared UI elements (buttons, labels, states) |
| 2 | `forms` | Form field labels and placeholders |
| 3 | `nav` | Navigation items |
| 4 | `theme` | Theme-related strings |
| 5 | `landing` | Landing page |
| 6 | `auth` | Authentication flows |
| 7 | `sectors` | Sector definitions |
| 8 | `feed` | Feed page components |
| 9 | `solutions` | Solutions page |
| 10 | `events` | Events & assemblies |
| 11 | `councilRooms` | Council rooms |
| 12 | `warRooms` | War rooms |
| 13 | `vrChambers` | VR consultation chambers |
| 14 | `moderation` | Content moderation |
| 15 | `digest` | Digest email settings |
| 16 | `analytics` | Digest analytics |
| 17 | `impactReport` | Impact reporting |
| 18 | `mentions` | Mentions |
| 19 | `settings` | Settings |
| 20 | `privacy` | Privacy settings |
| 21 | `profile` | User profiles |
| 22 | `tickets` | Event tickets |
| 23 | `milestones` | Milestones |
| 24 | `achievements` | Achievements & badges |
| 25 | `businessCard` | Digital business card |
| 26 | `widgets` | Embeddable widgets |
| 27 | `referral` | Referral system |
| 28 | `impactStory` | Impact story |
| 29 | `pwa` | PWA install prompt |
| 30 | `notifications` | Notifications |
| 31 | `network` | Network/connections |
| 32 | `leaderboard` | Impact leaderboard |
| 33 | `shareButton` | Share functionality |
| 34 | `admin` | Admin dashboard |
| 35 | `dialogs` | Dialog titles |
| 36 | `resourceTypes` | Resource pledge types |
| 37 | `certificates` | Blockchain certificates |
| 38 | `errors` | Error messages |
| 39 | `success` | Success messages |
| 40 | `canvas` | Canvas (WebGL) |
| 41 | `webgl` | WebGL |
| 42 | `crisis` | Crisis content reporting |

## Naming Conventions

- **Keys**: Use lowercase with camelCase for multi-word keys (e.g., `feed.postPublished`)
- **Plurals**: Use `_plural` suffix (e.g., `feed.likes_plural`)
- **Interpolation**: Use `{{variable}}` syntax
- **Nesting**: Group related keys under feature prefixes

## JSON Syntax Requirements

All locale files must be valid JSON:
- Property names must be in double quotes
- No trailing commas
- No comments

## Adding New Translations

When adding a new feature:
1. Identify the appropriate section in `en.json`
2. Add the key with the English translation
3. Test that the JSON is valid: `python3 -c "import json; json.load(open('frontend/src/locales/en.json'))"`
4. Run `python3 translate_all.py` to propagate to all locales (or manually translate)
5. Verify all locale files contain the new key

## Maintenance Scripts

- `audit_locales.py` - Audit all locales against en.json, report missing/empty keys
- `translate_all.py` - Translate missing/placeholder keys using Google Translate
- `FINAL_AUDIT_REPORT.json` - Latest comprehensive audit results

## Recent Changes (2026-04-29)

- ✅ Completed full translation audit of all 33 locale files
- ✅ Translated ~11,700 missing/placeholder keys using automated script
- ✅ Achieved 100% coverage across all languages
- ✅ Resolved all `[TRANSLATE]`, `[TODO]`, `[FIXME]` placeholders
- ✅ Added crisis module (28 keys) to all languages

## Notes

- **RTL Languages:** Arabic (ar) and Hebrew (he) are right-to-left. Ensure CSS supports `dir="rtl"`.
- **Translation Quality:** Machine-translated via Google Translate. Human review recommended for critical content.
- **Orphaned Keys:** 23 `feed.*` keys exist in all locales but not in `en.json`. See `AUDIT_FINDINGS.md` for details.
- **Short Strings:** Values like "✓", "OK", "No" are legitimate translations, not placeholders.

## Resources

- [React i18next Documentation](https://react.i18next.com/)
- [i18next Documentation](https://www.i18next.com/)
- `I18N_IMPLEMENTATION_SUMMARY.md` - Backend i18n system overview
- `I18N_CODE_REVIEW_REPORT.md` - Code review and analysis
- `TRANSLATION_COMPLETE.md` - Translation completion report

---

*Last updated: 2026-04-29*
