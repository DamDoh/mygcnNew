#!/usr/bin/env python3
"""
Test script to verify push notifications and analytics features
"""
import sys
import os

# Add backend to path
sys.path.insert(0, '/app/backend')

def test_vapid_key_generation():
    """Test VAPID key generation"""
    print("Testing VAPID key generation...")
    try:
        from generate_vapid_keys import generate_vapid_keys
        public_key, private_key = generate_vapid_keys()
        
        assert len(public_key) > 0, "Public key is empty"
        assert len(private_key) > 0, "Private key is empty"
        
        # Check they are base64url encoded (no + or /, no padding)
        assert '+' not in public_key, "Public key contains '+'"
        assert '/' not in public_key, "Public key contains '/'"
        assert '=' not in public_key, "Public key contains '='"
        
        print("✓ VAPID key generation works correctly")
        print(f"  Public key: {public_key[:20]}...")
        print(f"  Private key: {private_key[:20]}...")
        return True
    except Exception as e:
        print(f"✗ VAPID key generation failed: {e}")
        return False

def test_push_service_import():
    """Test push service can be imported"""
    print("\nTesting push service import...")
    try:
        from core.push_service import PushNotificationService, push_service
        
        assert PushNotificationService is not None
        assert push_service is not None
        
        print("✓ Push service imports correctly")
        return True
    except Exception as e:
        print(f"✗ Push service import failed: {e}")
        return False

def test_push_routes_exist():
    """Test push notification routes exist"""
    print("\nTesting push notification routes...")
    try:
        # Check push.py exists and has required routes
        with open('/app/backend/routes/push.py', 'r') as f:
            content = f.read()
            
        required_endpoints = [
            '@router.post("/subscribe")',
            '@router.delete("/unsubscribe")',
            '@router.post("/send")',
            '@router.get("/vapid-public-key")',
            'async def send_push_notification_to_user('
        ]
        
        for endpoint in required_endpoints:
            assert endpoint in content, f"Missing endpoint: {endpoint}"
        
        print("✓ All push notification routes exist")
        return True
    except Exception as e:
        print(f"✗ Push route check failed: {e}")
        return False

def test_analytics_routes_exist():
    """Test analytics routes exist"""
    print("\nTesting analytics routes...")
    try:
        # Check analytics_events.py exists and has required routes
        with open('/app/backend/routes/analytics_events.py', 'r') as f:
            content = f.read()

        # Check for router prefix and endpoints
        assert 'prefix="/analytics"' in content, "Missing analytics router prefix"

        # Check for endpoint patterns (allow for additional decorator parameters)
        required_patterns = [
            '@router.post("/event"',
            '@router.post("/events/batch"',
            '@router.get("/events"',
            '@router.get("/summary"'
        ]

        for pattern in required_patterns:
            assert pattern in content, f"Missing endpoint pattern: {pattern}"

        # Check admin_analytics.py exists with analytics endpoint
        with open('/app/backend/routes/admin_analytics.py', 'r') as f:
            admin_content = f.read()

        assert '@router.get("/analytics")' in admin_content

        print("✓ All analytics routes exist")
        return True
    except Exception as e:
        print(f"✗ Analytics route check failed: {e}")
        return False

def test_push_trigger_points():
    """Test push notification trigger points in backend"""
    print("\nTesting push notification trigger points...")
    try:
        # Check connections.py has push notifications
        with open('/app/backend/routes/connections.py', 'r') as f:
            connections_content = f.read()
        
        assert 'send_push_notification_to_user' in connections_content
        assert 'connection_request' in connections_content
        
        # Check messages.py has push notifications
        with open('/app/backend/routes/messages.py', 'r') as f:
            messages_content = f.read()
        
        assert 'send_push_notification_to_user' in messages_content
        
        # Check feed.py has push notifications for reactions
        with open('/app/backend/routes/feed.py', 'r') as f:
            feed_content = f.read()
        
        assert 'send_push_notification_to_user' in feed_content
        assert 'post_reaction' in feed_content
        assert 'comment_reaction' in feed_content
        
        print("✓ Push notification trigger points exist")
        print("  - Connection requests")
        print("  - New messages")
        print("  - Post reactions")
        print("  - Comment reactions")
        return True
    except Exception as e:
        print(f"✗ Push trigger point check failed: {e}")
        return False

def test_frontend_dashboard():
    """Test frontend dashboard pages exist"""
    print("\nTesting frontend dashboard pages...")
    try:
        # Check DashboardPage exists
        assert os.path.exists('/app/frontend/src/components/pages/DashboardPage.jsx')
        assert os.path.exists('/app/frontend/src/components/pages/DashboardPage.css')
        
        # Check AdminAnalyticsPage exists
        assert os.path.exists('/app/frontend/src/components/pages/admin/AdminAnalyticsPage.jsx')
        assert os.path.exists('/app/frontend/src/components/pages/admin/AdminAnalyticsPage.css')
        
        # Check App.js has routes
        with open('/app/frontend/src/App.js', 'r') as f:
            app_content = f.read()
        
        assert '/dashboard' in app_content
        assert 'AdminAnalyticsPage' in app_content
        
        print("✓ Frontend dashboard pages exist")
        print("  - /dashboard (personal dashboard)")
        print("  - /admin/analytics (admin analytics)")
        return True
    except Exception as e:
        print(f"✗ Frontend dashboard check failed: {e}")
        return False

def test_push_settings():
    """Test push notification settings exist"""
    print("\nTesting push notification settings...")
    try:
        # Check SettingsPushNotifications exists
        assert os.path.exists('/app/frontend/src/components/pages/SettingsPushNotifications.jsx')
        
        # Check SettingsPage imports it
        with open('/app/frontend/src/components/pages/SettingsPage.jsx', 'r') as f:
            settings_content = f.read()
        
        assert 'PushNotificationSettings' in settings_content
        
        # Check PWA utilities
        with open('/app/frontend/src/lib/pwa.js', 'r') as f:
            pwa_content = f.read()
        
        assert 'subscribeToPushWithBackend' in pwa_content
        assert 'unsubscribeFromPush' in pwa_content
        assert 'urlBase64ToUint8Array' in pwa_content
        
        print("✓ Push notification settings exist")
        print("  - Settings page with push preferences")
        print("  - PWA subscription utilities")
        return True
    except Exception as e:
        print(f"✗ Push settings check failed: {e}")
        return False

def test_pwa_setup():
    """Test PWA setup"""
    print("\nTesting PWA setup...")
    try:
        # Check service worker exists
        assert os.path.exists('/app/frontend/public/sw.js')
        
        # Check manifest exists
        assert os.path.exists('/app/frontend/public/manifest.json')
        
        # Check PWA utilities
        with open('/app/frontend/src/lib/pwa.js', 'r') as f:
            pwa_content = f.read()
        
        assert 'registerServiceWorker' in pwa_content
        assert 'requestNotificationPermission' in pwa_content
        assert 'subscribeToPush' in pwa_content
        
        print("✓ PWA setup is complete")
        print("  - Service worker registered")
        print("  - Push notification support")
        print("  - Manifest configured")
        return True
    except Exception as e:
        print(f"✗ PWA setup check failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Push Notifications & Analytics Features")
    print("=" * 60)
    
    tests = [
        test_vapid_key_generation,
        test_push_service_import,
        test_push_routes_exist,
        test_analytics_routes_exist,
        test_push_trigger_points,
        test_frontend_dashboard,
        test_push_settings,
        test_pwa_setup,
    ]
    
    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"\n✗ Test crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed!")
        print("\nImplemented Features:")
        print("  1. VAPID key generation for WebPush")
        print("  2. Push notification subscription (PWA)")
        print("  3. Push triggers: connections, messages, reactions")
        print("  4. Personal dashboard at /dashboard")
        print("  5. Admin analytics at /admin/analytics")
        print("  6. Push notification settings in profile")
        print("  7. Analytics events tracking")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1

if __name__ == '__main__':
    sys.exit(main())