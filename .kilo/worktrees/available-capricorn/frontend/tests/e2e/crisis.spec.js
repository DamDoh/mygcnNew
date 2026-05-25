// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Crisis & Support E2E', () => {
  test('user can flag crisis from post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Click crisis flag on post
    await page.click('[data-testid="crisis-flag-button"]');

    // Fill crisis modal
    await page.click('[data-testid="crisis-severity-high"]');
    await page.fill('[data-testid="crisis-reason"]', 'User needs immediate help');
    await page.click('[data-testid="submit-crisis-flag"]');

    // Verify confirmation
    await expect(page.locator('[data-testid="crisis-confirmation"]')).toBeVisible();
  });

  test('user can view crisis resources', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Open crisis resources
    await page.click('[data-testid="crisis-resources-button"]');

    // Verify resources displayed
    await expect(page.locator('[data-testid="crisis-helpline"]')).toBeVisible();
    await expect(page.locator('[data-testid="crisis-text-line"]')).toBeVisible();
    await expect(page.locator('[data-testid="crisis-chat"]')).toBeVisible();
  });

  test('moderator can view crisis dashboard', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'moderator@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Navigate to crisis dashboard
    await page.click('[data-testid="moderate-nav"]');
    await page.click('[data-testid="crisis-dashboard-link"]');
    await expect(page).toHaveURL('/moderate/crisis');

    // Verify dashboard stats
    await expect(page.locator('[data-testid="open-crisis-count"]')).toBeVisible();
    await expect(page.locator('[data-testid="crisis-list"]')).toBeVisible();
  });

  test('moderator can assign playbook', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'moderator@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="moderate-nav"]');
    await page.click('[data-testid="crisis-dashboard-link"]');
    await expect(page).toHaveURL('/moderate/crisis');

    // Open crisis detail
    await page.click('[data-testid="crisis-item"]').first();
    await page.click('[data-testid="assign-playbook-button"]');
    await page.selectOption('[data-testid="playbook-select"]', 'suicide_prevention');
    await page.click('[data-testid="confirm-assign"]');

    // Verify assignment
    await expect(page.locator('[data-testid="assigned-playbook"]')).toContainText('suicide_prevention');
  });

  test('moderator can escalate crisis', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'moderator@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="moderate-nav"]');
    await page.click('[data-testid="crisis-dashboard-link"]');
    await page.click('[data-testid="crisis-item"]').first();
    await page.click('[data-testid="escalate-button"]');
    await page.click('[data-testid="confirm-escalate"]');

    // Verify escalation
    await expect(page.locator('[data-testid="crisis-status"]')).toContainText('escalated');
  });
});
