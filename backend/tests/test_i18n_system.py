"""
Comprehensive tests for Internationalization (i18n) System

Tests for translation management, locale-aware formatting,
timezone handling, RTL support, and PDF localization.
"""

import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from babel import Locale
import pytz
import json

pytestmark = pytest.mark.asyncio


class TestI18NSystemInfo:
    """Tests for i18n system information endpoints"""
    
    async def test_get_i18n_system_info(self, client):
        """Test getting i18n system configuration"""
        resp = client.get("/i18n/system")
        assert resp.status_code == 200
        
        data = resp.json()
        assert "supported_locales" in data
        assert "rtl_locales" in data
        assert "default_locale" in data
        assert "default_timezone" in data
        assert "features" in data
        
        # Verify features
        features = data["features"]
        assert features["locale_aware_formatting"] is True
        assert features["timezone_conversion"] is True
        assert features["rtl_support"] is True
        assert features["translation_fallback"] is True
        
        # Verify locales
        assert "en" in data["supported_locales"]
        assert "ar" in data["supported_locales"]
        assert "ar" in data["rtl_locales"]


class TestLocaleInfo:
    """Tests for locale information endpoints"""
    
    async def test_get_locale_info_english(self, client):
        """Test getting English locale info"""
        resp = client.get("/i18n/locale/en")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["code"] == "en"
        assert data["is_rtl"] is False
        assert data["direction"] == "ltr"
        assert "weekday_names" in data
        assert "month_names" in data
    
    async def test_get_locale_info_arabic(self, client):
        """Test getting Arabic locale info"""
        resp = client.get("/i18n/locale/ar")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["code"] == "ar"
        assert data["is_rtl"] is True
        assert data["direction"] == "rtl"
    
    async def test_get_locale_info_german(self, client):
        """Test getting German locale info"""
        resp = client.get("/i18n/locale/de")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["code"] == "de"
        assert data["is_rtl"] is False
    
    async def test_get_locale_info_unsupported(self, client):
        """Test getting unsupported locale info"""
        resp = client.get("/i18n/locale/xx")
        assert resp.status_code == 404


class TestTranslationManagement:
    """Tests for translation management endpoints"""
    
    async def test_list_translations(self, client):
        """Test listing translations"""
        resp = client.get("/i18n/translations?locale=en")
        assert resp.status_code == 200
        
        data = resp.json()
        assert "translations" in data
        assert "pagination" in data
    
    async def test_list_translations_with_namespace(self, client):
        """Test listing translations with namespace filter"""
        resp = client.get("/i18n/translations?namespace=events")
        assert resp.status_code == 200
    
    async def test_create_translation(self, client):
        """Test creating a new translation"""
        translation_data = {
            "key": "test.translation.key",
            "locale": "en",
            "value": "Test Translation Value"
        }
        
        resp = client.post("/i18n/translations", json=translation_data)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["key"] == "test.translation.key"
        assert data["locale"] == "en"
    
    async def test_create_translation_unsupported_locale(self, client):
        """Test creating translation with unsupported locale"""
        translation_data = {
            "key": "test.key",
            "locale": "xx",
            "value": "Test Value"
        }
        
        resp = client.post("/i18n/translations", json=translation_data)
        assert resp.status_code == 400
    
    async def test_create_translation_missing_fields(self, client):
        """Test creating translation with missing fields"""
        translation_data = {
            "key": "test.key"
            # Missing locale and value
        }
        
        resp = client.post("/i18n/translations", json=translation_data)
        assert resp.status_code == 400
    
    async def test_get_translation(self, client):
        """Test getting a specific translation"""
        # First create a translation
        translation_data = {
            "key": "test.get.key",
            "locale": "en",
            "value": "Test Get Value"
        }
        
        client.post("/i18n/translations", json=translation_data)
        
        # Then retrieve it
        resp = client.get("/i18n/translations/test.get.key?locale=en")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["key"] == "test.get.key"
        assert data["locale"] == "en"
        assert data["value"] == "Test Get Value"
    
    async def test_get_translation_not_found(self, client):
        """Test getting non-existent translation"""
        resp = client.get("/i18n/translations/nonexistent.key?locale=en")
        assert resp.status_code == 404
    
    async def test_update_translation(self, client):
        """Test updating a translation"""
        # First create a translation
        translation_data = {
            "key": "test.update.key",
            "locale": "en",
            "value": "Original Value"
        }
        
        client.post("/i18n/translations", json=translation_data)
        
        # Then update it
        update_data = {
            "locale": "en",
            "value": "Updated Value"
        }
        
        resp = client.put("/i18n/translations/test.update.key", json=update_data)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["key"] == "test.update.key"
    
    async def test_update_translation_unsupported_locale(self, client):
        """Test updating translation with unsupported locale"""
        update_data = {
            "locale": "xx",
            "value": "Test Value"
        }
        
        resp = client.put("/i18n/translations/test.key", json=update_data)
        assert resp.status_code == 400
    
    async def test_delete_translation(self, client):
        """Test deleting a translation"""
        # First create a translation
        translation_data = {
            "key": "test.delete.key",
            "locale": "en",
            "value": "Test Delete Value"
        }
        
        client.post("/i18n/translations", json=translation_data)
        
        # Then delete it
        resp = client.delete("/i18n/translations/test.delete.key?locale=en")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
    
    async def test_delete_translation_not_found(self, client):
        """Test deleting non-existent translation"""
        resp = client.delete("/i18n/translations/nonexistent.key?locale=en")
        assert resp.status_code == 404
    
    async def test_bulk_import_translations(self, client):
        """Test bulk importing translations"""
        translations = [
            {
                "key": f"bulk.test.key.{i}",
                "locale": "en",
                "value": f"Bulk Test Value {i}"
            }
            for i in range(5)
        ]
        
        resp = client.post("/i18n/translations/bulk-import", json=translations)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["result"]["success"] == 5
        assert data["result"]["failed"] == 0
    
    async def test_bulk_import_too_many_translations(self, client):
        """Test bulk importing too many translations"""
        translations = [
            {
                "key": f"bulk.test.key.{i}",
                "locale": "en",
                "value": f"Bulk Test Value {i}"
            }
            for i in range(1001)
        ]
        
        resp = client.post("/i18n/translations/bulk-import", json=translations)
        assert resp.status_code == 400


class TestLocaleAndTimezoneDetection:
    """Tests for locale and timezone detection"""
    
    async def test_detect_locale_from_headers(self, client):
        """Test detecting locale from Accept-Language header"""
        resp = client.get("/i18n/detect", headers={"Accept-Language": "ar"})
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["detected_locale"] == "ar"
        assert data["is_rtl"] is True
        assert data["direction"] == "rtl"
    
    async def test_detect_locale_default(self, client):
        """Test detecting default locale"""
        resp = client.get("/i18n/detect")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["detected_locale"] == "en"
        assert data["is_rtl"] is False


class TestUserLocalePreferences:
    """Tests for user locale preference management"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "i18n_test@example.com",
            "password": "testpass123",
            "full_name": "I18N Test",
            "sector": "A"
        }
    
    async def test_get_user_locale(self, client, test_user):
        """Test getting user's locale preference"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get user locale
        resp = client.get("/i18n/user/locale", headers=headers)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["user_id"] is not None
        assert "preferred_locale" in data
        assert "timezone" in data
    
    async def test_update_user_locale(self, client, test_user):
        """Test updating user's locale preference"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Update locale
        locale_data = {
            "preferred_locale": "ar",
            "timezone": "Asia/Riyadh"
        }
        
        resp = client.put("/i18n/user/locale", json=locale_data, headers=headers)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["preferred_locale"] == "ar"
        assert data["timezone"] == "Asia/Riyadh"
    
    async def test_update_user_locale_unsupported(self, client, test_user):
        """Test updating user's locale with unsupported locale"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Update with unsupported locale
        locale_data = {
            "preferred_locale": "xx"
        }
        
        resp = client.put("/i18n/user/locale", json=locale_data, headers=headers)
        assert resp.status_code == 400


class TestLocalizedEventContent:
    """Tests for localized event content"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "event_i18n_test@example.com",
            "password": "testpass123",
            "full_name": "Event I18N Test",
            "sector": "B"
        }
    
    async def test_get_localized_event(self, client, test_user):
        """Test getting event with localized content"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Test Event",
            "description": "Test event description",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["B"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    "title": "Test Session",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 101"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Get localized event
        resp = client.get(
            f"/events/{event_id}/localized?locale=en",
            headers=headers
        )
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["event_id"] == event_id
        assert "title_localized" in data
        assert "sessions_localized" in data
    
    async def test_update_localized_event_content(self, client, test_user):
        """Test updating localized event content"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Test Event",
            "description": "Test event description",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["B"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Update localized content
        content_data = {
            "title": "Événement de Test",
            "description": "Description de l'événement de test"
        }
        
        resp = client.put(
            f"/events/{event_id}/localized?locale=fr",
            json=content_data,
            headers=headers
        )
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["locale"] == "fr"


class TestEmailTemplateLocalization:
    """Tests for email template localization"""
    
    async def test_list_email_templates(self, client):
        """Test listing email templates"""
        resp = client.get("/i18n/email-templates")
        assert resp.status_code == 200
        
        data = resp.json()
        assert "templates" in data
        assert "total" in data
    
    async def test_list_email_templates_by_locale(self, client):
        """Test listing email templates by locale"""
        resp = client.get("/i18n/email-templates?locale=en")
        assert resp.status_code == 200
    
    async def test_create_email_template(self, client):
        """Test creating an email template"""
        template_data = {
            "name": "test_template",
            "locale": "en",
            "subject": "Test Email Subject",
            "body": "<html><body>Test Email Body</body></html>"
        }
        
        resp = client.post("/i18n/email-templates", json=template_data)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert "template_id" in data
    
    async def test_create_email_template_unsupported_locale(self, client):
        """Test creating email template with unsupported locale"""
        template_data = {
            "name": "test_template",
            "locale": "xx",
            "subject": "Test Subject",
            "body": "Test Body"
        }
        
        resp = client.post("/i18n/email-templates", json=template_data)
        assert resp.status_code == 400
    
    async def test_get_email_template(self, client):
        """Test getting an email template"""
        # First create a template
        template_data = {
            "name": "test_get_template",
            "locale": "en",
            "subject": "Test Subject",
            "body": "Test Body"
        }
        
        client.post("/i18n/email-templates", json=template_data)
        
        # Then retrieve it
        resp = client.get("/i18n/email-templates/test_get_template?locale=en")
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["name"] == "test_get_template"
        assert data["locale"] == "en"
    
    async def test_update_email_template(self, client):
        """Test updating an email template"""
        # First create a template
        template_data = {
            "name": "test_update_template",
            "locale": "en",
            "subject": "Original Subject",
            "body": "Original Body"
        }
        
        client.post("/i18n/email-templates", json=template_data)
        
        # Then update it
        update_data = {
            "locale": "en",
            "subject": "Updated Subject",
            "body": "Updated Body"
        }
        
        resp = client.put(
            "/i18n/email-templates/test_update_template",
            json=update_data
        )
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["locale"] == "en"
    
    async def test_render_email_template(self, client):
        """Test rendering an email template"""
        # First create a template
        template_data = {
            "name": "test_render_template",
            "locale": "en",
            "subject": "Hello {{name}}",
            "body": "<html><body>Hello {{name}}, welcome to {{event_name}}!</body></html>"
        }
        
        client.post("/i18n/email-templates", json=template_data)
        
        # Then render it
        render_data = {
            "template_name": "test_render_template",
            "locale": "en",
            "context": {
                "name": "John",
                "event_name": "Test Event"
            }
        }
        
        resp = client.post("/i18n/email-templates/render", json=render_data)
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert "rendered" in data
        assert "John" in data["rendered"]["subject"]
        assert "John" in data["rendered"]["body"]
        assert "Test Event" in data["rendered"]["body"]
    
    async def test_render_email_template_not_found(self, client):
        """Test rendering non-existent email template"""
        render_data = {
            "template_name": "nonexistent_template",
            "locale": "en",
            "context": {}
        }
        
        resp = client.post("/i18n/email-templates/render", json=render_data)
        assert resp.status_code == 404


class TestPDFLocalization:
    """Tests for PDF localization"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "pdf_i18n_test@example.com",
            "password": "testpass123",
            "full_name": "PDF I18N Test",
            "sector": "C"
        }
    
    async def test_generate_localized_pdf_english(self, client, test_user):
        """Test generating localized PDF in English"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "PDF Test Event",
            "description": "Test event for PDF generation",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome", "Sessions", "Closing"],
            "sessions": [
                {
                    "id": "pdf-session-1",
                    "title": "PDF Test Session",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Virtual Room 1",
                    "speakers": ["user-123"]
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Generate PDF
        resp = client.get(
            f"/events/{event_id}/schedule/pdf?locale=en",
            headers=headers
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert "attachment" in resp.headers["content-disposition"]
        
        # Verify PDF content (basic check)
        pdf_content = resp.content
        assert len(pdf_content) > 0
        # PDF should start with PDF magic number
        assert pdf_content[:4] == b'%PDF'
    
    async def test_generate_localized_pdf_arabic(self, client, test_user):
        """Test generating localized PDF in Arabic (RTL)"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "حدث اختبار PDF",
            "description": "حدث اختبار لتوليد PDF",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["ترحيب", "جلسات", "ختام"],
            "sessions": [
                {
                    "id": "pdf-ar-session-1",
                    "title": "جلسة اختبار PDF",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "الغرفة الافتراضية 1"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Generate PDF in Arabic
        resp = client.get(
            f"/events/{event_id}/schedule/pdf?locale=ar",
            headers=headers
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        
        # Verify PDF content
        pdf_content = resp.content
        assert len(pdf_content) > 0
        assert pdf_content[:4] == b'%PDF'
    
    async def test_generate_localized_pdf_german(self, client, test_user):
        """Test generating localized PDF in German"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "PDF Test Veranstaltung",
            "description": "Testveranstaltung für PDF-Generierung",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Willkommen", "Sitzungen", "Abschluss"],
            "sessions": [
                {
                    "id": "pdf-de-session-1",
                    "title": "PDF-Testsitzung",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Virtueller Raum 1"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Generate PDF in German
        resp = client.get(
            f"/events/{event_id}/schedule/pdf?locale=de",
            headers=headers
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        
        # Verify PDF content
        pdf_content = resp.content
        assert len(pdf_content) > 0
        assert pdf_content[:4] == b'%PDF'
    
    async def test_generate_pdf_different_formats(self, client, test_user):
        """Test generating PDF in different page formats"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "PDF Format Test",
            "description": "Test PDF generation with different formats",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Test"],
            "sessions": [
                {
                    "id": "pdf-format-session-1",
                    "title": "Format Test Session",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 1"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Test different formats
        for fmt in ["letter", "A4", "legal"]:
            resp = client.get(
                f"/events/{event_id}/schedule/pdf?locale=en&format={fmt}",
                headers=headers
            )
            assert resp.status_code == 200
            assert resp.headers["content-type"] == "application/pdf"
            assert len(resp.content) > 0
    
    async def test_generate_pdf_preview(self, client, test_user):
        """Test PDF preview endpoint"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "PDF Preview Test",
            "description": "Test PDF preview",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Test"],
            "sessions": [
                {
                    "id": "pdf-preview-session-1",
                    "title": "Preview Test Session",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 1"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Get PDF preview
        resp = client.post(
            f"/events/{event_id}/schedule/pdf/preview?locale=en",
            headers=headers
        )
        assert resp.status_code == 200
        
        data = resp.json()
        assert data["status"] == "success"
        assert data["event_id"] == event_id
        assert data["locale"] == "en"
        assert "estimated_pages" in data
        assert "content_summary" in data
    
    async def test_generate_pdf_unauthorized(self, client):
        """Test PDF generation without authorization"""
        resp = client.get("/events/nonexistent/schedule/pdf?locale=en")
        assert resp.status_code == 404
    
    async def test_generate_pdf_unsupported_locale(self, client, test_user):
        """Test PDF generation with unsupported locale"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "PDF Test",
            "description": "Test",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["C"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Test"],
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Try to generate PDF with unsupported locale
        resp = client.get(
            f"/events/{event_id}/schedule/pdf?locale=xx",
            headers=headers
        )
        assert resp.status_code == 400


class TestI18nUtilities:
    """Tests for i18n utility functions"""
    
    async def test_format_datetime_locale(self):
        """Test datetime formatting for different locales"""
        from backend.core.i18n import i18n
        
        dt = datetime(2026, 4, 27, 10, 30, 0, tzinfo=timezone.utc)
        
        # English format
        en_formatted = i18n.format_datetime(dt, 'en', 'UTC', format='medium')
        assert en_formatted is not None
        
        # German format
        de_formatted = i18n.format_datetime(dt, 'de', 'UTC', format='medium')
        assert de_formatted is not None
        
        # Arabic format
        ar_formatted = i18n.format_datetime(dt, 'ar', 'UTC', format='medium')
        assert ar_formatted is not None
    
    async def test_format_number_locale(self):
        """Test number formatting for different locales"""
        from backend.core.i18n import i18n
        
        # English format
        en_formatted = i18n.format_number(1234.56, 'en')
        assert en_formatted is not None
        
        # German format (uses comma as decimal separator)
        de_formatted = i18n.format_number(1234.56, 'de')
        assert de_formatted is not None
    
    async def test_format_currency_locale(self):
        """Test currency formatting for different locales"""
        from backend.core.i18n import i18n
        
        # USD in English
        usd_en = i18n.format_currency(1234.56, 'USD', 'en')
        assert usd_en is not None
        
        # EUR in German
        eur_de = i18n.format_currency(1234.56, 'EUR', 'de')
        assert eur_de is not None
    
    async def test_timezone_conversion(self):
        """Test timezone conversion"""
        from backend.core.i18n import i18n
        
        dt = datetime(2026, 4, 27, 10, 30, 0, tzinfo=timezone.utc)
        
        # Convert from UTC to New York
        converted = i18n.convert_timezone(dt, 'UTC', 'America/New_York')
        assert converted is not None
        assert converted.tzinfo is not None
        
        # Convert from New York to Tokyo
        converted2 = i18n.convert_timezone(converted, 'America/New_York', 'Asia/Tokyo')
        assert converted2 is not None
        assert converted2.tzinfo is not None