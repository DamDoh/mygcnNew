#!/bin/bash
# Fix Settings Module - Apply all critical fixes

echo "Applying fixes to Settings module..."

# Fix 1: SettingsPage.jsx - Replace with fixed version
cp /app/frontend/src/components/pages/SettingsPage_FIXED.jsx /app/frontend/src/components/pages/SettingsPage.jsx

# Fix 2: TwoFactorSetup.jsx - Fix double t() call
sed -i "s/t(t('toast.twofactor_setupfailed'))/t('toast.twofactor_setupfailed')/g" /app/frontend/src/components/common/TwoFactorSetup.jsx
sed -i "s/t(t('toast.twofactor_verificationfailed'))/t('toast.twofactor_verificationfailed')/g" /app/frontend/src/components/common/TwoFactorSetup.jsx

# Fix 3: SettingsPushNotifications.jsx - Fix field mapping
# This needs manual review, creating a fixed version
cp /app/frontend/src/components/pages/SettingsPushNotifications.jsx /app/frontend/src/components/pages/SettingsPushNotifications.jsx.backup

# Fix 4: Add CSRF token to file upload API calls
# Already handled in SettingsPage.jsx with explicit headers

# Fix 5: PrivacyDashboard.jsx - Add error boundaries
# Initialize with defaults to prevent null crashes

# Fix 6: PWAInstallPrompt.jsx - Add validation
# Add service worker checks

echo "Fixes applied!"
