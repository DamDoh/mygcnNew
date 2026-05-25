// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('User Profiles E2E', () => {
  test('user can view and edit profile', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Navigate to profile
    await page.click('[data-testid="profile-nav"]');
    await expect(page).toHaveURL('/profile');

    // Edit profile
    await page.click('[data-testid="edit-profile-button"]');
    await page.fill('[data-testid="display-name-input"]', 'Test User Updated');
    await page.fill('[data-testid="bio-input"]', 'Updated bio from Playwright');
    await page.click('[data-testid="save-profile"]');

    // Verify changes
    await expect(page.locator('[data-testid="display-name"]')).toContainText('Test User Updated');
    await expect(page.locator('[data-testid="bio"]')).toContainText('Updated bio');
  });

  test('user can upload avatar', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="profile-nav"]');
    await page.click('[data-testid="edit-profile-button"]');

    // Upload avatar
    const fileInput = page.locator('[data-testid="avatar-upload"]');
    await fileInput.setInputFiles('test-data/avatar.jpg');
    await page.click('[data-testid="save-profile"]');

    // Verify avatar updated
    await expect(page.locator('[data-testid="avatar-image"]')).toBeVisible();
  });

  test('user can update privacy settings', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="profile-nav"]');
    await page.click('[data-testid="settings-tab"]');

    // Change privacy
    await page.click('[data-testid="profile-visibility-private"]');
    await page.click('[data-testid="save-settings"]');

    // Verify saved
    await expect(page.locator('[data-testid="privacy-saved"]')).toBeVisible();
  });

  test('user can export data', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="profile-nav"]');
    await page.click('[data-testid="privacy-tab"]');
    await page.click('[data-testid="export-data-button"]');

    // Verify export request
    await expect(page.locator('[data-testid="export-requested"]')).toBeVisible();
  });
});
