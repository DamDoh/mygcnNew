"""
Internationalization (i18n) System for Event Management

Provides comprehensive translation, localization, and timezone handling
for the entire Events module.

Features:
- Translation storage and retrieval
- Locale-aware formatting (dates, times, numbers, currencies)
- Timezone handling and conversion
- RTL language support
- Translation fallback mechanisms
- Database content translation
- Email template localization
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
import pytz
from babel import Locale
from babel.dates import format_datetime, format_date, format_time, get_timezone
from babel.numbers import format_number, format_currency, format_decimal
from babel.core import UnknownLocaleError
import re


# Supported locales - matches frontend locale files
SUPPORTED_LOCALES = [
    'en', 'ar', 'de', 'bg', 'cs', 'da', 'el', 'es', 'et', 'fi', 'fr',
    'hr', 'hu', 'it', 'ja', 'km', 'ko', 'lt', 'lv', 'mt', 'nl', 'no',
    'pl', 'pt', 'ro', 'ru', 'sk', 'sl', 'sr', 'sv', 'th', 'tr', 'uk',
    'vi', 'zh', 'he', 'fa', 'hi', 'id', 'ms', 'sw', 'tl', 'ur'
]

# RTL locales
RTL_LOCALES = ['ar', 'he', 'fa', 'ur']

# Default locale
DEFAULT_LOCALE = 'en'

# Default timezone
DEFAULT_TIMEZONE = 'UTC'


class I18NService:
    """Core i18n service for translation and localization"""
    
    def __init__(self):
        self.translations: Dict[str, Dict[str, str]] = {}
        self._load_translations()
    
    def _load_translations(self):
        """Load translations from database or files"""
        # In production, this would load from MongoDB collection
        # For now, we'll use a simple in-memory store
        # Translations are managed via API endpoints
        pass
    
    def get_locale(self, locale_code: str) -> Locale:
        """Get Babel Locale object for locale code"""
        try:
            return Locale.parse(locale_code)
        except (ValueError, UnknownLocaleError):
            return Locale.parse(DEFAULT_LOCALE)
    
    def is_rtl(self, locale_code: str) -> bool:
        """Check if locale is right-to-left"""
        return locale_code in RTL_LOCALES
    
    def get_direction(self, locale_code: str) -> str:
        """Get text direction (ltr or rtl)"""
        return 'rtl' if self.is_rtl(locale_code) else 'ltr'
    
    def format_datetime(
        self,
        dt: datetime,
        locale: str = DEFAULT_LOCALE,
        timezone_str: str = DEFAULT_TIMEZONE,
        format: str = 'medium'
    ) -> str:
        """Format datetime for locale with timezone conversion"""
        # Convert to target timezone
        tz = pytz.timezone(timezone_str)
        if dt.tzinfo is None:
            dt = pytz.UTC.localize(dt)
        dt_local = dt.astimezone(tz)
        
        locale_obj = self.get_locale(locale)
        return format_datetime(dt_local, format=format, locale=locale_obj)
    
    def format_date(
        self,
        dt: datetime,
        locale: str = DEFAULT_LOCALE,
        timezone_str: str = DEFAULT_TIMEZONE,
        format: str = 'medium'
    ) -> str:
        """Format date for locale"""
        tz = pytz.timezone(timezone_str)
        if dt.tzinfo is None:
            dt = pytz.UTC.localize(dt)
        dt_local = dt.astimezone(tz)
        
        locale_obj = self.get_locale(locale)
        return format_date(dt_local, format=format, locale=locale_obj)
    
    def format_time(
        self,
        dt: datetime,
        locale: str = DEFAULT_LOCALE,
        timezone_str: str = DEFAULT_TIMEZONE,
        format: str = 'short'
    ) -> str:
        """Format time for locale"""
        tz = pytz.timezone(timezone_str)
        if dt.tzinfo is None:
            dt = pytz.UTC.localize(dt)
        dt_local = dt.astimezone(tz)
        
        locale_obj = self.get_locale(locale)
        return format_time(dt_local, format=format, locale=locale_obj)
    
    def format_number(
        self,
        number: float,
        locale: str = DEFAULT_LOCALE,
        format: str = 'standard'
    ) -> str:
        """Format number for locale"""
        locale_obj = self.get_locale(locale)
        return format_number(number, format=format, locale=locale_obj)
    
    def format_currency(
        self,
        amount: float,
        currency: str,
        locale: str = DEFAULT_LOCALE
    ) -> str:
        """Format currency for locale"""
        locale_obj = self.get_locale(locale)
        return format_currency(amount, currency, locale=locale_obj)
    
    def format_decimal(
        self,
        number: float,
        locale: str = DEFAULT_LOCALE,
        format: Optional[str] = None
    ) -> str:
        """Format decimal for locale"""
        locale_obj = self.get_locale(locale)
        return format_decimal(number, format=format, locale=locale_obj)
    
    def convert_timezone(
        self,
        dt: datetime,
        from_tz: str,
        to_tz: str
    ) -> datetime:
        """Convert datetime between timezones"""
        from_zone = pytz.timezone(from_tz)
        to_zone = pytz.timezone(to_tz)
        
        if dt.tzinfo is None:
            dt = from_zone.localize(dt)
        
        return dt.astimezone(to_zone)
    
    def get_timezone_info(self, timezone_str: str) -> Dict[str, Any]:
        """Get timezone information"""
        tz = pytz.timezone(timezone_str)
        now = datetime.now(tz)
        
        return {
            'timezone': timezone_str,
            'offset': now.strftime('%z'),
            'name': tz.tzname(now),
            'is_dst': now.dst() != timedelta(0) if hasattr(tz, 'dst') else False
        }
    
    def get_user_timezone_from_locale(self, locale_code: str) -> str:
        """Get default timezone for locale"""
        # Map locales to common timezones
        timezone_map = {
            'en': 'America/New_York',
            'ar': 'Asia/Riyadh',
            'de': 'Europe/Berlin',
            'fr': 'Europe/Paris',
            'ja': 'Asia/Tokyo',
            'zh': 'Asia/Shanghai',
            'ko': 'Asia/Seoul',
            'hi': 'Asia/Kolkata',
            'es': 'Europe/Madrid',
            'pt': 'Europe/Lisbon',
            'ru': 'Europe/Moscow',
            'he': 'Asia/Jerusalem',
            'fa': 'Asia/Tehran',
        }
        return timezone_map.get(locale_code, DEFAULT_TIMEZONE)


# Global i18n service instance
i18n = I18NService()


def get_locale_from_request(headers: Dict[str, str], user_locale: Optional[str] = None) -> str:
    """Determine locale from request headers and user preference"""
    # Priority: user preference > Accept-Language header > default
    if user_locale and user_locale in SUPPORTED_LOCALES:
        return user_locale
    
    accept_language = headers.get('accept-language', '')
    if accept_language:
        # Parse Accept-Language header
        languages = accept_language.split(',')
        for lang in languages:
            lang_code = lang.split(';')[0].strip().split('-')[0]
            if lang_code in SUPPORTED_LOCALES:
                return lang_code
    
    return DEFAULT_LOCALE


def get_timezone_from_request(headers: Dict[str, str], user_timezone: Optional[str] = None) -> str:
    """Determine timezone from request headers and user preference"""
    if user_timezone:
        try:
            pytz.timezone(user_timezone)
            return user_timezone
        except pytz.UnknownTimeZoneError:
            pass
    
    # Try to get from headers
    timezone_header = headers.get('x-timezone')
    if timezone_header:
        try:
            pytz.timezone(timezone_header)
            return timezone_header
        except pytz.UnknownTimeZoneError:
            pass
    
    return DEFAULT_TIMEZONE


class TranslationManager:
    """Manages translation storage and retrieval from database"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.translations
    
    async def get_translation(
        self,
        key: str,
        locale: str = DEFAULT_LOCALE,
        fallback: bool = True
    ) -> Optional[str]:
        """Get translation for key and locale"""
        translation = await self.collection.find_one({
            'key': key,
            'locale': locale
        })
        
        if translation:
            return translation['value']
        
        # Fallback to default locale
        if fallback and locale != DEFAULT_LOCALE:
            return await self.get_translation(key, DEFAULT_LOCALE, False)
        
        return None
    
    async def set_translation(
        self,
        key: str,
        locale: str,
        value: str
    ) -> bool:
        """Set translation for key and locale"""
        result = await self.collection.update_one(
            {'key': key, 'locale': locale},
            {'$set': {
                'value': value,
                'updated_at': datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
        return result.acknowledged
    
    async def delete_translation(self, key: str, locale: str) -> bool:
        """Delete translation for key and locale"""
        result = await self.collection.delete_one({
            'key': key,
            'locale': locale
        })
        return result.acknowledged
    
    async def get_all_translations(
        self,
        locale: Optional[str] = None,
        namespace: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all translations, optionally filtered by locale or namespace"""
        query = {}
        if locale:
            query['locale'] = locale
        if namespace:
            query['key'] = {'$regex': f'^{namespace}'}
        
        cursor = self.collection.find(query)
        return await cursor.to_list(length=None)
    
    async def bulk_import_translations(
        self,
        translations: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Bulk import translations"""
        result = {'success': 0, 'failed': 0}
        
        for trans in translations:
            try:
                success = await self.set_translation(
                    trans['key'],
                    trans['locale'],
                    trans['value']
                )
                if success:
                    result['success'] += 1
                else:
                    result['failed'] += 1
            except Exception:
                result['failed'] += 1
        
        return result


class LocalizedContentManager:
    """Manages localized content in database"""
    
    def __init__(self, db):
        self.db = db
    
    def get_localized_field(
        self,
        document: Dict[str, Any],
        field: str,
        locale: str,
        fallback: bool = True
    ) -> Any:
        """Get localized field from document"""
        # Check for localized field (e.g., 'title_i18n')
        i18n_field = f'{field}_i18n'
        if i18n_field in document:
            if locale in document[i18n_field]:
                return document[i18n_field][locale]
            if fallback and DEFAULT_LOCALE in document[i18n_field]:
                return document[i18n_field][DEFAULT_LOCALE]
        
        # Return default field
        return document.get(field)
    
    def set_localized_field(
        self,
        document: Dict[str, Any],
        field: str,
        locale: str,
        value: Any
    ) -> Dict[str, Any]:
        """Set localized field in document"""
        i18n_field = f'{field}_i18n'
        if i18n_field not in document:
            document[i18n_field] = {}
        
        document[i18n_field][locale] = value
        return document


class EmailTemplateManager:
    """Manages localized email templates"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.email_templates
    
    async def get_template(
        self,
        template_name: str,
        locale: str = DEFAULT_LOCALE,
        fallback: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Get email template for locale"""
        template = await self.collection.find_one({
            'name': template_name,
            'locale': locale
        })
        
        if template:
            return template
        
        # Fallback to default locale
        if fallback and locale != DEFAULT_LOCALE:
            return await self.get_template(template_name, DEFAULT_LOCALE, False)
        
        return None
    
    async def render_template(
        self,
        template_name: str,
        locale: str,
        context: Dict[str, Any]
    ) -> Dict[str, str]:
        """Render email template with context"""
        template = await self.get_template(template_name, locale)
        
        if not template:
            raise ValueError(f'Template {template_name} not found')
        
        # Simple string replacement
        subject = template.get('subject', '')
        body = template.get('body', '')
        
        for key, value in context.items():
            placeholder = f'{{{key}}}'
            subject = subject.replace(placeholder, str(value))
            body = body.replace(placeholder, str(value))
        
        return {
            'subject': subject,
            'body': body,
            'locale': locale
        }


# Utility functions for common formatting tasks

def format_event_datetime(
    dt: datetime,
    locale: str = DEFAULT_LOCALE,
    timezone_str: str = DEFAULT_TIMEZONE
) -> str:
    """Format event datetime in a user-friendly way"""
    return i18n.format_datetime(dt, locale, timezone_str, format='full')


def format_event_duration(
    start: datetime,
    end: datetime,
    locale: str = DEFAULT_LOCALE
) -> str:
    """Format event duration"""
    duration = end - start
    hours = int(duration.total_seconds() // 3600)
    minutes = int((duration.total_seconds() % 3600) // 60)
    
    locale_obj = i18n.get_locale(locale)
    
    if hours > 0:
        if minutes > 0:
            return f"{hours}h {minutes}m"
        return f"{hours}h"
    return f"{minutes}m"


def get_weekday_name(
    weekday: int,
    locale: str = DEFAULT_LOCALE,
    abbreviated: bool = False
) -> str:
    """Get weekday name for locale"""
    locale_obj = i18n.get_locale(locale)
    
    if abbreviated:
        return locale_obj.days['format']['wide'][weekday][:3]
    return locale_obj.days['format']['wide'][weekday]


def get_month_name(
    month: int,
    locale: str = DEFAULT_LOCALE,
    abbreviated: bool = False
) -> str:
    """Get month name for locale"""
    locale_obj = i18n.get_locale(locale)
    
    if abbreviated:
        return locale_obj.months['format']['wide'][month][:3]
    return locale_obj.months['format']['wide'][month]


# RTL-aware text processing

def is_rtl_text(text: str) -> bool:
    """Check if text contains RTL characters"""
    rtl_ranges = [
        '\u0590-\u05FF',  # Hebrew
        '\u0600-\u06FF',  # Arabic
        '\u0750-\u077F',  # Arabic Supplement
        '\u08A0-\u08FF',  # Arabic Extended-A
        '\uFB50-\uFDFF',  # Arabic Presentation Forms-A
        '\uFE70-\uFEFF',  # Arabic Presentation Forms-B
        '\u0400-\u04FF',  # Cyrillic (some RTL)
    ]
    
    for rtl_range in rtl_ranges:
        start, end = rtl_range.split('-')
        pattern = f'[{chr(int(start, 16))}-{chr(int(end, 16))}]'
        if re.search(pattern, text):
            return True
    
    return False


def apply_rtl_direction(text: str, locale: str) -> str:
    """Apply RTL direction to text if needed"""
    if i18n.is_rtl(locale) or is_rtl_text(text):
        return f'\u202B{text}\u202C'  # RLE + PDF
    return text


# Export key functions
__all__ = [
    'i18n',
    'get_locale_from_request',
    'get_timezone_from_request',
    'TranslationManager',
    'LocalizedContentManager',
    'EmailTemplateManager',
    'format_event_datetime',
    'format_event_duration',
    'get_weekday_name',
    'get_month_name',
    'is_rtl_text',
    'apply_rtl_direction',
    'SUPPORTED_LOCALES',
    'RTL_LOCALES',
    'DEFAULT_LOCALE',
    'DEFAULT_TIMEZONE',
]