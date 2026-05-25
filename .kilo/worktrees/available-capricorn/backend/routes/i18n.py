"""
Internationalization (i18n) API Routes

Provides endpoints for managing translations, locale preferences,
and localized content for the Events module.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid

from core.database import db
from core.auth import get_current_user
from core.i18n import (
    i18n,
    TranslationManager,
    LocalizedContentManager,
    EmailTemplateManager,
    get_locale_from_request,
    get_timezone_from_request,
    SUPPORTED_LOCALES,
    RTL_LOCALES,
    DEFAULT_LOCALE,
    DEFAULT_TIMEZONE
)
from models.schemas import (
    UserProfile,
    ProfileUpdate,
    SessionTemplateCreate,
    SessionTemplateResponse
)

router = APIRouter(tags=["i18n - Internationalization"])

# Initialize managers (will be set when app starts)
translation_manager: Optional[TranslationManager] = None
content_manager: Optional[LocalizedContentManager] = None
email_template_manager: Optional[EmailTemplateManager] = None


def get_translation_manager() -> TranslationManager:
    """Get or create translation manager"""
    global translation_manager
    if translation_manager is None:
        translation_manager = TranslationManager(db)
    return translation_manager


def get_content_manager() -> LocalizedContentManager:
    """Get or create content manager"""
    global content_manager
    if content_manager is None:
        content_manager = LocalizedContentManager(db)
    return content_manager


def get_email_template_manager() -> EmailTemplateManager:
    """Get or create email template manager"""
    global email_template_manager
    if email_template_manager is None:
        email_template_manager = EmailTemplateManager(db)
    return email_template_manager


# ============================================================================
# System Information
# ============================================================================

@router.get("/i18n/system")
async def get_i18n_system_info():
    """
    Get i18n system configuration and supported locales.
    """
    return {
        "supported_locales": SUPPORTED_LOCALES,
        "rtl_locales": RTL_LOCALES,
        "default_locale": DEFAULT_LOCALE,
        "default_timezone": DEFAULT_TIMEZONE,
        "total_locales": len(SUPPORTED_LOCALES),
        "features": {
            "locale_aware_formatting": True,
            "timezone_conversion": True,
            "rtl_support": True,
            "translation_fallback": True,
            "database_content_translation": True,
            "email_template_localization": True,
            "pdf_localization": True
        }
    }


@router.get("/i18n/locale/{locale_code}")
async def get_locale_info(locale_code: str):
    """
    Get detailed information about a specific locale.
    """
    if locale_code not in SUPPORTED_LOCALES:
        raise HTTPException(
            status_code=404,
            detail=f"Locale '{locale_code}' not supported"
        )
    
    locale_obj = i18n.get_locale(locale_code)
    
    return {
        "code": locale_code,
        "name": locale_obj.get_display_name(),
        "english_name": locale_obj.get_display_name('en'),
        "is_rtl": i18n.is_rtl(locale_code),
        "direction": i18n.get_direction(locale_code),
        "language_code": locale_obj.language,
        "territory": locale_obj.territory,
        "timezone": i18n.get_user_timezone_from_locale(locale_code),
        "date_formats": {
            "short": i18n.format_date(datetime.now(timezone.utc), locale_code, format='short'),
            "medium": i18n.format_date(datetime.now(timezone.utc), locale_code, format='medium'),
            "long": i18n.format_date(datetime.now(timezone.utc), locale_code, format='long'),
            "full": i18n.format_date(datetime.now(timezone.utc), locale_code, format='full')
        },
        "time_formats": {
            "short": i18n.format_time(datetime.now(timezone.utc), locale_code, format='short'),
            "medium": i18n.format_time(datetime.now(timezone.utc), locale_code, format='medium'),
            "long": i18n.format_time(datetime.now(timezone.utc), locale_code, format='long'),
            "full": i18n.format_time(datetime.now(timezone.utc), locale_code, format='full')
        },
        "weekday_names": {
            "abbreviated": [i18n.get_weekday_name(i, locale_code, abbreviated=True) for i in range(7)],
            "wide": [i18n.get_weekday_name(i, locale_code, abbreviated=False) for i in range(7)]
        },
        "month_names": {
            "abbreviated": [i18n.get_month_name(i+1, locale_code, abbreviated=True) for i in range(12)],
            "wide": [i18n.get_month_name(i+1, locale_code, abbreviated=False) for i in range(12)]
        }
    }


# ============================================================================
# Translation Management
# ============================================================================

@router.get("/i18n/translations")
async def list_translations(
    locale: Optional[str] = Query(None, description="Filter by locale"),
    namespace: Optional[str] = Query(None, description="Filter by namespace (e.g., 'events.schedule')"),
    key: Optional[str] = Query(None, description="Filter by exact key match"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page")
):
    """
    List all translations with optional filtering.
    """
    manager = get_translation_manager()
    
    query = {}
    if locale:
        if locale not in SUPPORTED_LOCALES:
            raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
        query['locale'] = locale
    if namespace:
        query['key'] = {'$regex': f'^{namespace}'}
    if key:
        query['key'] = key
    
    skip = (page - 1) * limit
    cursor = manager.collection.find(query).skip(skip).limit(limit)
    translations = await cursor.to_list(length=limit)
    
    total = await manager.collection.count_documents(query)
    
    return {
        "translations": translations,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }


@router.get("/i18n/translations/{key}")
async def get_translation(
    key: str,
    locale: str = Query(DEFAULT_LOCALE, description="Locale code")
):
    """
    Get a specific translation by key and locale.
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_translation_manager()
    translation = await manager.get_translation(key, locale)
    
    if not translation:
        raise HTTPException(
            status_code=404,
            detail=f"Translation not found for key '{key}' and locale '{locale}'"
        )
    
    return {
        "key": key,
        "locale": locale,
        "value": translation
    }


@router.post("/i18n/translations")
async def create_translation(
    translation_data: Dict[str, str]
):
    """
    Create a new translation.
    
    Request body:
    - key: Translation key (e.g., 'events.schedule.title')
    - locale: Locale code (e.g., 'en', 'ar')
    - value: Translated text
    """
    required_fields = ['key', 'locale', 'value']
    for field in required_fields:
        if field not in translation_data:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required field: {field}"
            )
    
    key = translation_data['key']
    locale = translation_data['locale']
    value = translation_data['value']
    
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_translation_manager()
    success = await manager.set_translation(key, locale, value)
    
    if not success:
        raise HTTPException(
            status_code=500,
            detail="Failed to create translation"
        )
    
    return {
        "status": "success",
        "message": "Translation created",
        "key": key,
        "locale": locale
    }


@router.put("/i18n/translations/{key}")
async def update_translation(
    key: str,
    translation_data: Dict[str, str]
):
    """
    Update an existing translation.
    
    Request body:
    - locale: Locale code
    - value: New translated text
    """
    if 'locale' not in translation_data or 'value' not in translation_data:
        raise HTTPException(
            status_code=400,
            detail="Missing required fields: locale, value"
        )
    
    locale = translation_data['locale']
    value = translation_data['value']
    
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_translation_manager()
    success = await manager.set_translation(key, locale, value)
    
    if not success:
        raise HTTPException(
            status_code=500,
            detail="Failed to update translation"
        )
    
    return {
        "status": "success",
        "message": "Translation updated",
        "key": key,
        "locale": locale
    }


@router.delete("/i18n/translations/{key}")
async def delete_translation(
    key: str,
    locale: str = Query(..., description="Locale code")
):
    """
    Delete a translation.
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_translation_manager()
    success = await manager.delete_translation(key, locale)
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Translation not found for key '{key}' and locale '{locale}'"
        )
    
    return {
        "status": "success",
        "message": "Translation deleted",
        "key": key,
        "locale": locale
    }


@router.post("/i18n/translations/bulk-import")
async def bulk_import_translations(
    translations: List[Dict[str, str]]
):
    """
    Bulk import translations.
    
    Request body: List of translation objects
    [
        {"key": "...", "locale": "...", "value": "..."},
        ...
    ]
    """
    if not translations:
        raise HTTPException(
            status_code=400,
            detail="No translations provided"
        )
    
    if len(translations) > 1000:
        raise HTTPException(
            status_code=400,
            detail="Too many translations. Maximum 1000 per request"
        )
    
    manager = get_translation_manager()
    result = await manager.bulk_import_translations(translations)
    
    return {
        "status": "success",
        "message": "Bulk import completed",
        "result": result
    }


# ============================================================================
# Locale and Timezone Detection
# ============================================================================

@router.get("/i18n/detect")
async def detect_locale_and_timezone(request=None):
    """
    Detect locale and timezone from request headers.
    """
    headers = {}
    if request:
        headers = dict(request.headers)
    
    detected_locale = get_locale_from_request(headers)
    detected_timezone = get_timezone_from_request(headers)
    
    return {
        "detected_locale": detected_locale,
        "detected_timezone": detected_timezone,
        "is_rtl": i18n.is_rtl(detected_locale),
        "direction": i18n.get_direction(detected_locale)
    }


# ============================================================================
# User Locale Preferences
# ============================================================================

@router.get("/i18n/user/locale")
async def get_user_locale(current_user: dict = Depends(get_current_user)):
    """
    Get current user's locale preference.
    """
    # Get user's preferred locale from profile
    user = await db.users.find_one(
        {"id": current_user["id"]},
        {"_id": 0, "preferred_locale": 1, "timezone": 1}
    )
    
    preferred_locale = user.get("preferred_locale", DEFAULT_LOCALE) if user else DEFAULT_LOCALE
    timezone = user.get("timezone", DEFAULT_TIMEZONE) if user else DEFAULT_TIMEZONE
    
    return {
        "user_id": current_user["id"],
        "preferred_locale": preferred_locale,
        "timezone": timezone,
        "is_rtl": i18n.is_rtl(preferred_locale),
        "direction": i18n.get_direction(preferred_locale)
    }


@router.put("/i18n/user/locale")
async def update_user_locale(
    locale_data: Dict[str, str],
    current_user: dict = Depends(get_current_user)
):
    """
    Update user's locale preference.
    
    Request body:
    - preferred_locale: Locale code (e.g., 'en', 'ar')
    - timezone: Timezone (e.g., 'America/New_York')
    """
    preferred_locale = locale_data.get('preferred_locale')
    timezone = locale_data.get('timezone')
    
    if preferred_locale and preferred_locale not in SUPPORTED_LOCALES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported locale: {preferred_locale}"
        )
    
    if timezone:
        try:
            pytz.timezone(timezone)
        except pytz.UnknownTimeZoneError:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown timezone: {timezone}"
            )
    
    update_data = {}
    if preferred_locale:
        update_data['preferred_locale'] = preferred_locale
    if timezone:
        update_data['timezone'] = timezone
    
    result = await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=404,
            detail="User not found or no changes made"
        )
    
    return {
        "status": "success",
        "message": "Locale preference updated",
        "user_id": current_user["id"],
        "preferred_locale": preferred_locale,
        "timezone": timezone
    }


# ============================================================================
# Localized Content for Events
# ============================================================================

@router.get("/events/{event_id}/localized")
async def get_localized_event(
    event_id: str,
    locale: str = Query(DEFAULT_LOCALE, description="Locale code"),
    current_user: dict = Depends(get_current_user)
):
    """
    Get event with localized content.
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    content_manager = get_content_manager()
    
    # Localize event fields
    localized_event = {
        **event,
        "title_localized": content_manager.get_localized_field(event, "title", locale),
        "description_localized": content_manager.get_localized_field(event, "description", locale),
        "locale": locale
    }
    
    # Localize sessions
    if "sessions" in event:
        localized_sessions = []
        for session in event["sessions"]:
            localized_session = {
                **session,
                "title_localized": content_manager.get_localized_field(session, "title", locale),
                "description_localized": content_manager.get_localized_field(session, "description", locale),
                "location_localized": content_manager.get_localized_field(session, "location", locale)
            }
            localized_sessions.append(localized_session)
        localized_event["sessions_localized"] = localized_sessions
    
    # Localize activities
    if "activities" in event:
        localized_activities = []
        for activity in event["activities"]:
            localized_activity = {
                **activity,
                "title_localized": content_manager.get_localized_field(activity, "title", locale),
                "description_localized": content_manager.get_localized_field(activity, "description", locale)
            }
            localized_activities.append(localized_activity)
        localized_event["activities_localized"] = localized_activities
    
    return localized_event


@router.put("/events/{event_id}/localized")
async def update_localized_event(
    event_id: str,
    locale: str,
    content_data: Dict[str, str],
    current_user: dict = Depends(get_current_user)
):
    """
    Update localized content for an event.
    
    Request body:
    - title: Localized title
    - description: Localized description
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    content_manager = get_content_manager()
    
    # Update localized fields
    if "title" in content_data:
        event = content_manager.set_localized_field(event, "title", locale, content_data["title"])
    if "description" in content_data:
        event = content_manager.set_localized_field(event, "description", locale, content_data["description"])
    
    result = await db.events.update_one(
        {"id": event_id},
        {"$set": event}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Event not found or no changes made"
        )
    
    return {
        "status": "success",
        "message": "Localized content updated",
        "event_id": event_id,
        "locale": locale
    }


# ============================================================================
# Email Template Localization
# ============================================================================

@router.get("/i18n/email-templates")
async def list_email_templates(
    locale: Optional[str] = Query(None, description="Filter by locale")
):
    """
    List all email templates.
    """
    if locale and locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_email_template_manager()
    
    query = {}
    if locale:
        query['locale'] = locale
    
    cursor = manager.collection.find(query)
    templates = await cursor.to_list(length=None)
    
    return {
        "templates": templates,
        "total": len(templates)
    }


@router.get("/i18n/email-templates/{template_name}")
async def get_email_template(
    template_name: str,
    locale: str = Query(DEFAULT_LOCALE, description="Locale code")
):
    """
    Get an email template for a specific locale.
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_email_template_manager()
    template = await manager.get_template(template_name, locale)
    
    if not template:
        raise HTTPException(
            status_code=404,
            detail=f"Template '{template_name}' not found for locale '{locale}'"
        )
    
    return template


@router.post("/i18n/email-templates")
async def create_email_template(
    template_data: Dict[str, Any]
):
    """
    Create a new email template.
    
    Request body:
    - name: Template name
    - locale: Locale code
    - subject: Email subject
    - body: Email body (HTML or plain text)
    """
    required_fields = ['name', 'locale', 'subject', 'body']
    for field in required_fields:
        if field not in template_data:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required field: {field}"
            )
    
    locale = template_data['locale']
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_email_template_manager()
    
    template_doc = {
        "id": str(uuid.uuid4()),
        "name": template_data['name'],
        "locale": locale,
        "subject": template_data['subject'],
        "body": template_data['body'],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    result = await manager.collection.insert_one(template_doc)
    
    return {
        "status": "success",
        "message": "Email template created",
        "template_id": str(result.inserted_id)
    }


@router.put("/i18n/email-templates/{template_name}")
async def update_email_template(
    template_name: str,
    template_data: Dict[str, Any]
):
    """
    Update an email template.
    
    Request body:
    - locale: Locale code
    - subject: New subject (optional)
    - body: New body (optional)
    """
    if 'locale' not in template_data:
        raise HTTPException(
            status_code=400,
            detail="Missing required field: locale"
        )
    
    locale = template_data['locale']
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_email_template_manager()
    
    update_data = {
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    if 'subject' in template_data:
        update_data['subject'] = template_data['subject']
    if 'body' in template_data:
        update_data['body'] = template_data['body']
    
    result = await manager.collection.update_one(
        {"name": template_name, "locale": locale},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Template '{template_name}' not found for locale '{locale}'"
        )
    
    return {
        "status": "success",
        "message": "Email template updated",
        "template_name": template_name,
        "locale": locale
    }


@router.post("/i18n/email-templates/render")
async def render_email_template(
    render_data: Dict[str, Any]
):
    """
    Render an email template with context.
    
    Request body:
    - template_name: Template name
    - locale: Locale code
    - context: Dict of context variables
    """
    required_fields = ['template_name', 'locale', 'context']
    for field in required_fields:
        if field not in render_data:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required field: {field}"
            )
    
    template_name = render_data['template_name']
    locale = render_data['locale']
    context = render_data['context']
    
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    manager = get_email_template_manager()
    
    try:
        rendered = await manager.render_template(template_name, locale, context)
        return {
            "status": "success",
            "rendered": rendered
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))