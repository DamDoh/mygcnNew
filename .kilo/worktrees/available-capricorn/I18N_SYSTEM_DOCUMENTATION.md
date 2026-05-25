# Internationalization (i18n) System - Complete Documentation

## Overview

This document provides comprehensive documentation for the Internationalization (i18n) system implemented for the Event Management System. The system provides full multilingual support for backend APIs, database content, generated documents (PDFs, emails), and frontend components.

## Architecture

### System Components

```

                    Frontend (React + i18next)                  
  - Locale detection from user preferences                      
  - Translation key management                                   
  - RTL layout support                                           

                              ↑↓

                  API Layer (FastAPI)                           
  - Locale detection from headers                                
  - User preference integration                                  
  - i18n-aware response formatting                               

                              ↑↓

              i18n Core (backend/core/i18n.py)                  
  - I18NService: Core translation & formatting                  
  - TranslationManager: Database translation storage             
  - LocalizedContentManager: Document field translation         
  - EmailTemplateManager: Localized email templates             

                              ↑↓

                  Database (MongoDB)                            
  - translations collection: Key-value translations             
  - email_templates collection: Localized email templates       
  - events collection: Localized content fields                 

```

### Key Features

1. **Translation Management**
   - Dynamic translation storage and retrieval
   - Namespace-based organization
   - Fallback to default locale
   - Bulk import/export

2. **Locale-Aware Formatting**
   - Date and time formatting
   - Number formatting
   - Currency formatting
   - Locale-specific decimal separators

3. **Timezone Handling**
   - Automatic timezone conversion
   - User preference-based timezone
   - Event timezone awareness
   - Daylight saving time support

4. **RTL Language Support**
   - Automatic text direction detection
   - RTL-aware PDF generation
   - Layout mirroring for Arabic/Hebrew

5. **Translation Fallback**
   - Hierarchical fallback (locale → default)
   - Missing translation handling
   - Graceful degradation

6. **Database Content Translation**
   - Field-level translation storage
   - Dynamic content localization
   - Multi-language document support

7. **Email Template Localization**
   - Template per locale
   - Context variable interpolation
   - HTML and plain text support

8. **PDF Localization**
   - Locale-aware PDF generation
   - RTL layout support
   - Localized headers and labels
   - Multi-format support (Letter, A4, Legal)

## Supported Locales

### Complete Locale List

```python
SUPPORTED_LOCALES = [
    'en',    # English
    'ar',    # Arabic (RTL)
    'de',    # German
    'bg',    # Bulgarian
    'cs',    # Czech
    'da',    # Danish
    'el',    # Greek
    'es',    # Spanish
    'et',    # Estonian
    'fi',    # Finnish
    'fr',    # French
    'hr',    # Croatian
    'hu',    # Hungarian
    'it',    # Italian
    'ja',    # Japanese
    'km',    # Khmer
    'ko',    # Korean
    'lt',    # Lithuanian
    'lv',    # Latvian
    'mt',    # Maltese
    'nl',    # Dutch
    'no',    # Norwegian
    'pl',    # Polish
    'pt',    # Portuguese
    'ro',    # Romanian
    'ru',    # Russian
    'sk',    # Slovak
    'sl',    # Slovenian
    'sr',    # Serbian
    'sv',    # Swedish
    'th',    # Thai
    'tr',    # Turkish
    'uk',    # Ukrainian
    'vi',    # Vietnamese
    'zh',    # Chinese
    'he',    # Hebrew (RTL)
    'fa',    # Persian/Farsi (RTL)
    'hi',    # Hindi
    'id',    # Indonesian
    'ms',    # Malay
    'sw',    # Swahili
    'tl',    # Tagalog
    'ur',    # Urdu (RTL)
]
```

### RTL Locales

```python
RTL_LOCALES = ['ar', 'he', 'fa', 'ur']
```

### Default Configuration

```python
DEFAULT_LOCALE = 'en'
DEFAULT_TIMEZONE = 'UTC'
```

## API Endpoints

### 1. System Information

#### Get i18n System Configuration

```
GET /i18n/system
```

**Response:**
```json
{
  "supported_locales": ["en", "ar", "de", ...],
  "rtl_locales": ["ar", "he", "fa", "ur"],
  "default_locale": "en",
  "default_timezone": "UTC",
  "total_locales": 42,
  "features": {
    "locale_aware_formatting": true,
    "timezone_conversion": true,
    "rtl_support": true,
    "translation_fallback": true,
    "database_content_translation": true,
    "email_template_localization": true,
    "pdf_localization": true
  }
}
```

#### Get Locale Information

```
GET /i18n/locale/{locale_code}
```

**Response:**
```json
{
  "code": "ar",
  "name": "العربية",
  "english_name": "Arabic",
  "is_rtl": true,
  "direction": "rtl",
  "language_code": "ar",
  "territory": null,
  "timezone": "Asia/Riyadh",
  "date_formats": {
    "short": "٢٧/٤/٢٠٢٦",
    "medium": "٢٧ أبريل ٢٠٢٦",
    "long": "٢٧ أبريل ٢٠٢٦ الساعة ١٢:٠٠ ص",
    "full": "الاثنين، ٢٧ أبريل ٢٠٢٦ الساعة ١٢:٠٠ ص بتوقيت العالمي المنسق"
  },
  "time_formats": {
    "short": "١٢:٠٠ ص",
    "medium": "١٢:٠٠:٠٠ ص",
    "long": "١٢:٠٠:٠٠ ص بتوقيت العالمي المنسق",
    "full": "١٢:٠٠:٠٠ ص بتوقيت العالمي المنسق"
  },
  "weekday_names": {
    "abbreviated": ["أحد", "إثنين", "ثلاثاء", ...],
    "wide": ["الأحد", "الإثنين", "الثلاثاء", ...]
  },
  "month_names": {
    "abbreviated": ["يناير", "فبراير", "مارس", ...],
    "wide": ["يناير", "فبراير", "مارس", ...]
  }
}
```

### 2. Translation Management

#### List Translations

```
GET /i18n/translations?locale=en&namespace=events&key=title&page=1&limit=50
```

**Query Parameters:**
- `locale` (optional): Filter by locale code
- `namespace` (optional): Filter by namespace (e.g., 'events.schedule')
- `key` (optional): Filter by exact key match
- `page` (optional): Page number (default: 1)
- `limit` (optional): Items per page (default: 50, max: 100)

**Response:**
```json
{
  "translations": [
    {
      "_id": "...",
      "key": "events.schedule.title",
      "locale": "en",
      "value": "Event Schedule",
      "updated_at": "2026-04-27T00:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 50,
    "total": 150,
    "pages": 3
  }
}
```

#### Get Translation

```
GET /i18n/translations/{key}?locale=en
```

**Response:**
```json
{
  "key": "events.schedule.title",
  "locale": "en",
  "value": "Event Schedule"
}
```

#### Create Translation

```
POST /i18n/translations
Content-Type: application/json
```

**Request Body:**
```json
{
  "key": "events.schedule.new_key",
  "locale": "en",
  "value": "New Translation Value"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Translation created",
  "key": "events.schedule.new_key",
  "locale": "en"
}
```

#### Update Translation

```
PUT /i18n/translations/{key}
Content-Type: application/json
```

**Request Body:**
```json
{
  "locale": "en",
  "value": "Updated Translation Value"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Translation updated",
  "key": "events.schedule.new_key",
  "locale": "en"
}
```

#### Delete Translation

```
DELETE /i18n/translations/{key}?locale=en
```

**Response:**
```json
{
  "status": "success",
  "message": "Translation deleted",
  "key": "events.schedule.new_key",
  "locale": "en"
}
```

#### Bulk Import Translations

```
POST /i18n/translations/bulk-import
Content-Type: application/json
```

**Request Body:**
```json
[
  {
    "key": "events.schedule.key1",
    "locale": "en",
    "value": "Value 1"
  },
  {
    "key": "events.schedule.key2",
    "locale": "ar",
    "value": "القيمة 2"
  }
]
```

**Response:**
```json
{
  "status": "success",
  "message": "Bulk import completed",
  "result": {
    "success": 2,
    "failed": 0
  }
}
```

### 3. Locale and Timezone Detection

#### Detect Locale and Timezone

```
GET /i18n/detect
```

**Headers:**
- `Accept-Language`: Browser language preference
- `X-Timezone`: Client timezone

**Response:**
```json
{
  "detected_locale": "ar",
  "detected_timezone": "Asia/Riyadh",
  "is_rtl": true,
  "direction": "rtl"
}
```

### 4. User Locale Preferences

#### Get User Locale

```
GET /i18n/user/locale
Authorization: Bearer <token>
```

**Response:**
```json
{
  "user_id": "user-123",
  "preferred_locale": "ar",
  "timezone": "Asia/Riyadh",
  "is_rtl": true,
  "direction": "rtl"
}
```

#### Update User Locale

```
PUT /i18n/user/locale
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "preferred_locale": "ar",
  "timezone": "Asia/Riyadh"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Locale preference updated",
  "user_id": "user-123",
  "preferred_locale": "ar",
  "timezone": "Asia/Riyadh"
}
```

### 5. Localized Event Content

#### Get Localized Event

```
GET /events/{event_id}/localized?locale=ar
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": "event-123",
  "title": "حدث اختبار",
  "title_localized": "حدث اختبار",
  "description": "وصف الحدث",
  "description_localized": "وصف الحدث",
  "locale": "ar",
  "sessions_localized": [
    {
      "id": "session-1",
      "title": "جلسة اختبار",
      "title_localized": "جلسة اختبار",
      "location_localized": "الغرفة 101"
    }
  ]
}
```

#### Update Localized Event Content

```
PUT /events/{event_id}/localized?locale=fr
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "title": "Événement de Test",
  "description": "Description de l'événement"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Localized content updated",
  "event_id": "event-123",
  "locale": "fr"
}
```

### 6. Email Template Localization

#### List Email Templates

```
GET /i18n/email-templates?locale=en
```

**Response:**
```json
{
  "templates": [
    {
      "id": "template-123",
      "name": "event_invitation",
      "locale": "en",
      "subject": "You're invited to {{event_name}}",
      "body": "<html>...</html>",
      "created_at": "2026-04-27T00:00:00Z",
      "updated_at": "2026-04-27T00:00:00Z"
    }
  ],
  "total": 10
}
```

#### Get Email Template

```
GET /i18n/email-templates/{template_name}?locale=en
```

**Response:**
```json
{
  "id": "template-123",
  "name": "event_invitation",
  "locale": "en",
  "subject": "You're invited to {{event_name}}",
  "body": "<html>...</html>",
  "created_at": "2026-04-27T00:00:00Z",
  "updated_at": "2026-04-27T00:00:00Z"
}
```

#### Create Email Template

```
POST /i18n/email-templates
Content-Type: application/json
```

**Request Body:**
```json
{
  "name": "event_reminder",
  "locale": "en",
  "subject": "Reminder: {{event_name}} starts soon",
  "body": "<html><body>Hello {{name}}, ...</body></html>"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Email template created",
  "template_id": "template-456"
}
```

#### Update Email Template

```
PUT /i18n/email-templates/{template_name}
Content-Type: application/json
```

**Request Body:**
```json
{
  "locale": "en",
  "subject": "Updated Subject",
  "body": "<html><body>Updated Body</body></html>"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Email template updated",
  "template_name": "event_reminder",
  "locale": "en"
}
```

#### Render Email Template

```
POST /i18n/email-templates/render
Content-Type: application/json
```

**Request Body:**
```json
{
  "template_name": "event_invitation",
  "locale": "en",
  "context": {
    "name": "John Doe",
    "event_name": "Annual Conference"
  }
}
```

**Response:**
```json
{
  "status": "success",
  "rendered": {
    "subject": "You're invited to Annual Conference",
    "body": "<html><body>Hello John Doe, ...</body></html>",
    "locale": "en"
  }
}
```

### 7. PDF Localization

#### Generate Localized PDF

```
GET /events/{event_id}/schedule/pdf?locale=ar&format=A4&include_sessions=true&include_activities=true&include_speakers=true&include_conflicts=true
Authorization: Bearer <token>
```

**Query Parameters:**
- `locale` (optional): Locale code (default: 'en')
- `format` (optional): Page format - 'letter', 'A4', 'legal', 'tabloid' (default: 'letter')
- `include_sessions` (optional): Include sessions (default: true)
- `include_activities` (optional): Include activities (default: true)
- `include_speakers` (optional): Include speaker details (default: true)
- `include_conflicts` (optional): Include conflict warnings (default: true)

**Response:**
- Content-Type: application/pdf
- Content-Disposition: attachment; filename="event-{event_id}-schedule-{locale}.pdf"

#### Generate PDF Preview

```
POST /events/{event_id}/schedule/pdf/preview?locale=en
Authorization: Bearer <token>
```

**Response:**
```json
{
  "status": "success",
  "event_id": "event-123",
  "locale": "en",
  "format": "letter",
  "is_rtl": false,
  "direction": "ltr",
  "estimated_pages": 3,
  "content_summary": {
    "sessions": 5,
    "activities": 3,
    "speakers": 8
  },
  "file_size_estimate": "150 - 300 KB"
}
```

#### List PDF Templates

```
GET /i18n/pdf-templates?locale=en
```

**Response:**
```json
{
  "templates": [
    {
      "id": "standard",
      "name": "Standard Schedule",
      "description": "Basic event schedule with sessions and activities",
      "locales": ["en", "ar", "de", ...]
    }
  ],
  "total": 4,
  "supported_locales": ["en", "ar", "de", ...]
}
```

#### Generate Batch PDF

```
POST /events/batch/pdf?locale=en&format=A4
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "event_ids": ["event-1", "event-2", "event-3"]
}
```

**Response:**
- Content-Type: application/pdf
- Content-Disposition: attachment; filename="batch-schedule-{locale}.pdf"

## Usage Examples

### Python - Using i18n Service

```python
from backend.core.i18n import i18n
from datetime import datetime, timezone

# Format datetime for locale
dt = datetime.now(timezone.utc)
formatted = i18n.format_datetime(dt, 'ar', 'Asia/Riyadh', format='full')
print(formatted)  # الاثنين، ٢٧ أبريل ٢٠٢٦ الساعة ١٢:٠٠ ص بتوقيت العالمي المنسق

# Format number
number = i18n.format_number(1234.56, 'de')
print(number)  # 1.234,56

# Format currency
currency = i18n.format_currency(1234.56, 'EUR', 'de')
print(currency)  # 1.234,56 €

# Convert timezone
dt_utc = datetime.now(timezone.utc)
dt_ny = i18n.convert_timezone(dt_utc, 'UTC', 'America/New_York')

# Check if RTL
is_rtl = i18n.is_rtl('ar')  # True
direction = i18n.get_direction('ar')  # 'rtl'
```

### FastAPI - Using in Routes

```python
from fastapi import Depends
from backend.core.i18n import get_locale_from_request
from backend.core.i18n import TranslationManager

@router.get("/events")
async def list_events(
    request: Request,
    translation_manager: TranslationManager = Depends(get_translation_manager)
):
    # Detect locale from request
    locale = get_locale_from_request(dict(request.headers))
    
    # Get translation
    title = await translation_manager.get_translation(
        "events.title", 
        locale
    )
    
    return {"title": title, "locale": locale}
```

### JavaScript - Frontend Integration

```javascript
import { useTranslation } from 'react-i18next';

function EventSchedule() {
  const { t, i18n } = useTranslation();
  
  // Translate key
  const title = t('events.schedule.title');
  
  // Change language
  const changeLanguage = (lng) => {
    i18n.changeLanguage(lng);
  };
  
  // Check RTL
  const isRTL = i18n.dir() === 'rtl';
  
  return (
    <div dir={isRTL ? 'rtl' : 'ltr'}>
      <h1>{title}</h1>
    </div>
  );
}
```

### MongoDB - Storing Localized Content

```javascript
// Event document with localized fields
db.events.insertOne({
  id: "event-123",
  title: "Default Title",
  title_i18n: {
    en: "Conference",
    ar: "مؤتمر",
    de: "Konferenz"
  },
  description: "Default description",
  description_i18n: {
    en: "Annual conference",
    ar: "مؤتمر سنوي",
    de: "Jährliche Konferenz"
  }
});

// Query with localization
const event = await db.events.findOne({ id: "event-123" });
const localizedTitle = event.title_i18n?.ar || event.title;
```

## Database Schema

### Translations Collection

```javascript
{
  _id: ObjectId("..."),
  key: "events.schedule.title",
  locale: "en",
  value: "Event Schedule",
  updated_at: ISODate("2026-04-27T00:00:00Z")
}
```

**Indexes:**
```javascript
db.translations.createIndex({ key: 1, locale: 1 }, { unique: true });
db.translations.createIndex({ locale: 1 });
db.translations.createIndex({ key: 1 });
```

### Email Templates Collection

```javascript
{
  _id: ObjectId("..."),
  id: "template-123",
  name: "event_invitation",
  locale: "en",
  subject: "You're invited to {{event_name}}",
  body: "<html>...</html>",
  created_at: ISODate("2026-04-27T00:00:00Z"),
  updated_at: ISODate("2026-04-27T00:00:00Z")
}
```

**Indexes:**
```javascript
db.email_templates.createIndex({ name: 1, locale: 1 }, { unique: true });
db.email_templates.createIndex({ locale: 1 });
```

### Events Collection (Localized Fields)

```javascript
{
  id: "event-123",
  title: "Default Title",
  title_i18n: {
    en: "Conference",
    ar: "مؤتمر",
    de: "Konferenz"
  },
  description: "Default description",
  description_i18n: {
    en: "Annual conference",
    ar: "مؤتمر سنوي",
    de: "Jährliche Konferenz"
  },
  timezone: "UTC",
  starts_at: ISODate("2026-04-27T10:00:00Z"),
  ends_at: ISODate("2026-04-27T14:00:00Z"),
  sessions: [...],
  activities: [...]
}
```

## Configuration

### Environment Variables

```bash
# Default locale
DEFAULT_LOCALE=en

# Default timezone
DEFAULT_TIMEZONE=UTC

# Supported locales (comma-separated)
SUPPORTED_LOCALES=en,ar,de,bg,cs,da,el,es,et,fi,fr,hr,hu,it,ja,km,ko,lt,lv,mt,nl,no,pl,pt,ro,ru,sk,sl,sr,sv,th,tr,uk,vi,zh,he,fa,hi,id,ms,sw,tl,ur

# Enable/disable features
I18N_TRANSLATION_ENABLED=true
I18N_TIMEZONE_ENABLED=true
I18N_RTL_ENABLED=true
I18N_PDF_ENABLED=true
I18N_EMAIL_ENABLED=true
```

### FastAPI Configuration

```python
from backend.core.i18n import SUPPORTED_LOCALES, DEFAULT_LOCALE

app = FastAPI(
    title="Event Management System",
    openapi_url=f"/api/openapi.json",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Include i18n routers
from backend.routes.i18n import router as i18n_router
app.include_router(i18n_router, prefix="/api", tags=["i18n"])
```

## Extension Points

### Adding New Locale

1. **Add to supported locales list:**
```python
SUPPORTED_LOCALES.append('xx')  # Replace 'xx' with locale code
```

2. **Create locale file in frontend:**
```bash
cp frontend/src/locales/en.json frontend/src/locales/xx.json
```

3. **Translate strings:**
```bash
cd frontend/src/locales
python3 translate_all.py --target xx
```

4. **Add RTL support if needed:**
```python
RTL_LOCALES.append('xx')  # If RTL language
```

5. **Add timezone mapping (optional):**
```python
TIMEZONE_MAP['xx'] = 'Region/City'
```

### Adding New Translation Key

1. **Add to en.json:**
```json
{
  "events": {
    "new_feature": {
      "title": "New Feature"
    }
  }
}
```

2. **Propagate to all locales:**
```bash
cd frontend/src/locales
python3 propagate_all_keys.py
```

3. **Use in code:**
```javascript
const title = t('events.new_feature.title');
```

### Adding New Email Template

1. **Create template via API:**
```bash
curl -X POST http://localhost:8000/api/i18n/email-templates \
  -H "Content-Type: application/json" \
  -d '{
    "name": "new_template",
    "locale": "en",
    "subject": "Subject {{variable}}",
    "body": "<html><body>Content {{variable}}</body></html>"
  }'
```

2. **Create for each locale:**
```bash
# Repeat for ar, de, fr, etc.
```

3. **Use in code:**
```python
from backend.core.i18n import get_email_template_manager

manager = get_email_template_manager()
rendered = await manager.render_template(
    'new_template',
    'en',
    {'variable': 'value'}
)
```

### Customizing PDF Templates

1. **Create custom template function:**
```python
def generate_custom_pdf(event, locale='en'):
    # Custom logic here
    pass
```

2. **Register in router:**
```python
@router.post("/events/{event_id}/pdf/custom")
async def generate_custom_pdf_endpoint(
    event_id: str,
    locale: str = 'en'
):
    return await generate_custom_pdf(event, locale)
```

## Best Practices

### 1. Translation Keys
- Use descriptive, hierarchical keys
- Group by feature/module
- Avoid special characters
- Use dot notation for nesting

**Good:**
```
events.schedule.title
events.schedule.session.add
```

**Bad:**
```
title
event_schedule_title
```

### 2. Placeholders
- Use descriptive placeholder names
- Wrap in double curly braces
- Document in comments

**Good:**
```
Welcome, {{user_name}}! You have {{count}} new messages.
```

**Bad:**
```
Welcome, {{x}}! You have {{y}}.
```

### 3. Pluralization
- Use ICU MessageFormat for complex pluralization
- Handle zero, one, few, many, other cases
- Test with different languages

**Example:**
```javascript
// English: 1 speaker, 2 speakers
// Arabic: 0, 1, 2, 3, 4, 5+ speakers (different forms)
```

### 4. Date/Time Formatting
- Always specify timezone
- Use locale-aware formatting
- Consider user preferences
- Store in UTC, display in local time

### 5. RTL Support
- Test with actual RTL languages
- Check layout mirroring
- Verify text alignment
- Test bidirectional text

### 6. Fallback Strategy
- Always have default locale
- Log missing translations
- Monitor fallback usage
- Set up alerts for missing keys

## Testing

### Unit Tests

```python
import pytest
from backend.core.i18n import i18n

def test_format_datetime():
    dt = datetime(2026, 4, 27, 10, 30, 0, tzinfo=timezone.utc)
    result = i18n.format_datetime(dt, 'en', 'UTC')
    assert result is not None
    assert '2026' in result

def test_is_rtl():
    assert i18n.is_rtl('ar') is True
    assert i18n.is_rtl('en') is False

def test_translation_fallback():
    # Test that missing translations fall back to default
    pass
```

### Integration Tests

```python
async def test_localized_event(client):
    # Create event
    # Get localized version
    # Verify translations
    pass

async def test_pdf_generation(client):
    # Create event
    # Generate PDF
    # Verify content
    pass
```

### End-to-End Tests

```python
async def test_complete_i18n_flow(client):
    # Set user locale
    # Create localized content
    # Generate localized PDF
    # Send localized email
    # Verify all steps
    pass
```

## Monitoring and Analytics

### Key Metrics

1. **Translation Coverage**
   - Percentage of keys translated per locale
   - Missing translations by namespace
   - Fallback usage rate

2. **Locale Usage**
   - Active users per locale
   - Locale switching frequency
   - Default vs. non-default locale usage

3. **Performance**
   - Translation lookup time
   - PDF generation time
   - Email rendering time

4. **Quality**
   - Missing translation alerts
   - Fallback threshold breaches
   - User-reported issues

### Logging

```python
import logging

logger = logging.getLogger(__name__)

# Log missing translations
logger.warning(
    "Missing translation",
    extra={
        'key': key,
        'locale': locale,
        'fallback_locale': DEFAULT_LOCALE
    }
)

# Log locale usage
logger.info(
    "Locale selected",
    extra={
        'user_id': user_id,
        'locale': locale,
        'timezone': timezone
    }
)
```

### Alerts

```python
# Alert on high fallback rate
if fallback_rate > 0.1:  # 10%
    send_alert(
        "High translation fallback rate",
        f"{fallback_rate:.2%} of translations falling back"
    )

# Alert on missing critical translations
if missing_critical_keys:
    send_alert(
        "Missing critical translations",
        f"{len(missing_critical_keys)} keys missing"
    )
```

## Troubleshooting

### Issue: Translations Not Loading

**Check:**
1. Is locale in SUPPORTED_LOCALES?
2. Is translation key correct?
3. Is database connection working?
4. Are translations imported?

**Debug:**
```python
# Check if translation exists
translation = await manager.get_translation(key, locale)
print(f"Translation: {translation}")

# Check all translations for locale
all_trans = await manager.get_all_translations(locale=locale)
print(f"Total: {len(all_trans)}")
```

### Issue: PDF Generation Fails

**Check:**
1. Is locale supported?
2. Is ReportLab installed?
3. Is event data valid?
4. Are fonts available?

**Debug:**
```python
# Test basic PDF generation
from reportlab.pdfgen import canvas
c = canvas.Canvas("test.pdf")
c.drawString(100, 750, "Test")
c.save()
```

### Issue: RTL Layout Broken

**Check:**
1. Is locale in RTL_LOCALES?
2. Is direction set correctly?
3. Are styles RTL-aware?
4. Is text alignment correct?

**Debug:**
```python
# Check RTL detection
is_rtl = i18n.is_rtl('ar')
direction = i18n.get_direction('ar')
print(f"RTL: {is_rtl}, Direction: {direction}")

# Check text alignment
alignment = get_text_alignment('ar')
print(f"Alignment: {alignment}")
```

### Issue: Timezone Conversion Wrong

**Check:**
1. Is timezone string valid?
2. Is datetime timezone-aware?
3. Is pytz installed?
4. Is conversion logic correct?

**Debug:**
```python
import pytz

# Check timezone
tz = pytz.timezone('America/New_York')
print(f"Timezone: {tz}")

# Check datetime
dt = datetime.now(timezone.utc)
print(f"UTC: {dt}")
print(f"NY: {dt.astimezone(tz)}")
```

## Performance Optimization

### Caching

```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_cached_translation(key: str, locale: str) -> Optional[str]:
    """Cache translation lookups"""
    return await translation_manager.get_translation(key, locale)

# Clear cache when translations updated
def invalidate_cache():
    get_cached_translation.cache_clear()
```

### Batch Operations

```python
# Batch get translations
async def get_multiple_translations(
    keys: List[str],
    locale: str
) -> Dict[str, str]:
    query = {'key': {'$in': keys}, 'locale': locale}
    cursor = translation_manager.collection.find(query)
    translations = await cursor.to_list(length=None)
    return {t['key']: t['value'] for t in translations}
```

### Database Indexes

```javascript
// Ensure indexes exist
db.translations.createIndex({key: 1, locale: 1}, {unique: true});
db.translations.createIndex({locale: 1});
db.email_templates.createIndex({name: 1, locale: 1}, {unique: true});
```

## Security Considerations

### 1. Input Validation

```python
from pydantic import BaseModel, validator

class TranslationCreate(BaseModel):
    key: str
    locale: str
    value: str
    
    @validator('locale')
    def validate_locale(cls, v):
        if v not in SUPPORTED_LOCALES:
            raise ValueError(f'Unsupported locale: {v}')
        return v
```

### 2. Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/i18n/translations")
@limiter.limit("10/minute")
async def create_translation(request: Request, ...):
    pass
```

### 3. Authorization

```python
from backend.core.rbac import require_permission

@router.post("/i18n/translations")
@require_permission('translations.create')
async def create_translation(...):
    pass
```

### 4. XSS Prevention

```python
import html

# Escape HTML in translations
def safe_translate(key: str, locale: str) -> str:
    translation = await get_translation(key, locale)
    return html.escape(translation)
```

## Migration Guide

### From Existing System

1. **Export existing translations:**
```bash
python3 export_translations.py > translations_backup.json
```

2. **Import to new system:**
```bash
curl -X POST http://localhost:8000/api/i18n/translations/bulk-import \
  -H "Content-Type: application/json" \
  -d @translations_backup.json
```

3. **Update code to use new API:**
```python
# Old
from flask_babel import _
title = _('events.title')

# New
from backend.core.i18n import get_translation_manager
manager = get_translation_manager()
title = await manager.get_translation('events.title', locale)
```

### Database Migration

```javascript
// Migrate existing translations
db.old_translations.find().forEach(function(doc) {
    db.translations.insertOne({
        key: doc.key,
        locale: doc.locale,
        value: doc.value,
        updated_at: new Date()
    });
});
```

## Future Enhancements

### Planned Features

1. **Translation Memory**
   - Suggest similar translations
   - Machine translation integration
   - Translation consistency checks

2. **Context-Aware Translations**
   - Gender-aware translations
   - Formality levels
   - Regional variants

3. **Visual Editor**
   - Web-based translation interface
   - Real-time preview
   - Collaboration tools

4. **Analytics Dashboard**
   - Translation coverage visualization
   - Usage heatmaps
   - Quality metrics

5. **AI-Powered Suggestions**
   - Automatic translation suggestions
   - Context-aware recommendations
   - Quality scoring

### Experimental Features

1. **Real-Time Collaboration**
   - Multiple translators simultaneously
   - Conflict resolution
   - Version control

2. **Voice Translation**
   - Audio input for translations
   - Pronunciation guides
   - Speech synthesis

3. **Image Translation**
   - OCR for image text
   - In-context image translation
   - Layout preservation

## Support and Resources

### Documentation

- [API Reference](http://localhost:8000/api/docs)
- [Frontend i18n Guide](frontend/src/locales/I18N_IMPLEMENTATION.md)
- [Translation Key Reference](TRANSLATION_KEYS.md)

### Tools

- [Translation Management CLI](scripts/translate.py)
- [Locale Validator](scripts/validate_locales.py)
- [Missing Key Detector](scripts/find_missing_keys.py)

### Community

- [Translation Contribution Guide](CONTRIBUTING_TRANSLATIONS.md)
- [Locale-Specific Guidelines](LOCALES_GUIDE.md)
- [FAQ](I18N_FAQ.md)

## License

This i18n system}