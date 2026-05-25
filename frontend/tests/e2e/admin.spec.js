// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Admin & Moderation E2E', () => {
  test('admin can view content review queue', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'admin@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="admin-nav"]');
    await page.click('[data-testid="moderation-queue-link"]');
    await expect(page).toHaveURL('/admin/moderation');

    // Verify queue items
    await expect(page.locator('[data-testid="queue-item"]')).toBeVisible();
  });

  test('admin can ban user', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'admin@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="admin-nav"]');
    await page.click('[data-testid="user-management-link"]');
    await expect(page).toHaveURL('/admin/users');

    // Find and ban user
    await page.fill('[data-testid="user-search"]', 'spamuser@example.com');
    await page.click('[data-testid="search-users-button"]');
    await page.click('[data-testid="ban-user-button"]').first();
    await page.click('[data-testid="confirm-ban"]');

    // Verify ban
    await expect(page.locator('[data-testid="user-status"]').first()).toContainText('banned');
  });

  test('admin can view analytics', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'admin@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="admin-nav"]');
    await page.click('[data-testid="analytics-link"]');
    await expect(page).toHaveURL('/admin/analytics');

    // Verify charts
    await expect(page.locator('[data-testid="user-growth-chart"]')).toBeVisible();
    await expect(page.locator('[data-testid="engagement-chart"]')).toBeVisible();
  });

  test('admin can manage roles', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'admin@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="admin-nav"]');
    await page.click('[data-testid="roles-link"]');
    await expect(page).toHaveURL('/admin/roles');

    // Change role
    await page.click('[data-testid="edit-role-button"]').first();
    await page.selectOption('[data-testid="role-select"]', 'moderator');
    await page.click('[data-testid="save-role"]');

    // Verify change
    await expect(page.locator('[data-testid="user-role"]').first()).toContainText('moderator');
  });
});
