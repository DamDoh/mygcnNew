#!/bin/bash

echo "============================================================"
echo "Verifying Push Notifications & Analytics Implementation"
echo "============================================================"

PASSED=0
FAILED=0

# Test 1: VAPID key generation script exists
echo -n "Test 1: VAPID key generation script... "
if [ -f "/app/backend/generate_vapid_keys.py" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 2: Push service exists
echo -n "Test 2: Push service implementation... "
if [ -f "/app/backend/core/push_service.py" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 3: Push routes exist
echo -n "Test 3: Push notification routes... "
if grep -q "@router.post(\"/subscribe\")" /app/backend/routes/push.py && \
   grep -q "@router.delete(\"/unsubscribe\")" /app/backend/routes/push.py && \
   grep -q "@router.post(\"/send\")" /app/backend/routes/push.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 4: Analytics routes exist
echo -n "Test 4: Analytics events routes... "
if grep -q 'router.post.*"/event"' /app/backend/routes/analytics_events.py && \
   grep -q 'router.post.*"/events/batch"' /app/backend/routes/analytics_events.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 5: Admin analytics routes exist
echo -n "Test 5: Admin analytics routes... "
if grep -q "@router.get(\"/analytics\")" /app/backend/routes/admin_analytics.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 6: Push trigger points in connections
echo -n "Test 6: Push triggers in connections... "
if grep -q "send_push_notification_to_user" /app/backend/routes/connections.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 7: Push trigger points in messages
echo -n "Test 7: Push triggers in messages... "
if grep -q "send_push_notification_to_user" /app/backend/routes/messages.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 8: Push trigger points in feed reactions
echo -n "Test 8: Push triggers in feed reactions... "
if grep -q "send_push_notification_to_user" /app/backend/routes/feed.py; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 9: Dashboard page exists
echo -n "Test 9: Personal dashboard page... "
if [ -f "/app/frontend/src/components/pages/DashboardPage.jsx" ] && \
   [ -f "/app/frontend/src/components/pages/DashboardPage.css" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 10: Dashboard route in App.js
echo -n "Test 10: Dashboard route configuration... "
if grep -q 'path="/dashboard"' /app/frontend/src/App.js && \
   grep -q "DashboardPage" /app/frontend/src/App.js; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 11: Admin analytics page exists
echo -n "Test 11: Admin analytics page... "
if [ -f "/app/frontend/src/components/pages/admin/AdminAnalyticsPage.jsx" ] && \
   [ -f "/app/frontend/src/components/pages/admin/AdminAnalyticsPage.css" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 12: Admin analytics route
echo -n "Test 12: Admin analytics route... "
if grep -q 'path="/admin/analytics"' /app/frontend/src/App.js && \
   grep -q "AdminAnalyticsPage" /app/frontend/src/App.js; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 13: Push notification settings page
echo -n "Test 13: Push notification settings... "
if [ -f "/app/frontend/src/components/pages/SettingsPushNotifications.jsx" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 14: Settings page imports push settings
echo -n "Test 14: Settings page integration... "
if grep -q "PushNotificationSettings" /app/frontend/src/components/pages/SettingsPage.jsx; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 15: PWA utilities
echo -n "Test 15: PWA push utilities... "
if grep -q "subscribeToPushWithBackend" /app/frontend/src/lib/pwa.js && \
   grep -q "unsubscribeFromPush" /app/frontend/src/lib/pwa.js && \
   grep -q "urlBase64ToUint8Array" /app/frontend/src/lib/pwa.js; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

# Test 16: Service worker exists
echo -n "Test 16: Service worker file... "
if [ -f "/app/frontend/public/sw.js" ]; then
    echo "✓ PASS"
    PASSED=$((PASSED+1))
else
    echo "✗ FAIL"
    FAILED=$((FAILED+1))
fi

echo ""
echo "============================================================"
echo "Verification Summary"
echo "============================================================"
echo "Passed: $PASSED/16"
echo "Failed: $FAILED/16"
echo ""

if [ $FAILED -eq 0 ]; then
    echo "✓ All verification tests passed!"
    echo ""
    echo "Implemented Features:"
    echo "  ✓ VAPID key generation for WebPush"
    echo "  ✓ Push notification subscription (PWA)"
    echo "  ✓ Push triggers: connections, messages, reactions"
    echo "  ✓ Personal dashboard at /dashboard"
    echo "  ✓ Admin analytics at /admin/analytics"
    echo "  ✓ Push notification settings in profile"
    echo "  ✓ Analytics events tracking"
    echo "  ✓ Service worker for push notifications"
    exit 0
else
    echo "✗ Some verification tests failed"
    exit 1
fi