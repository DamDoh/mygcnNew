// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Search E2E', () => {
  test('user can search for users', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Use search
    await page.fill('[data-testid="global-search"]', 'John Doe');
    await page.click('[data-testid="search-submit"]');
    await expect(page).toHaveURL(/search/);

    // Verify results
    await expect(page.locator('[data-testid="search-result"]')).toBeVisible();
  });

  test('user can filter search results', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.fill('[data-testid="global-search"]', 'worship');
    await page.click('[data-testid="search-submit"]');

    // Filter by content type
    await page.click('[data-testid="filter-posts"]');
    await expect(page.locator('[data-testid="search-result"]')).toHaveCount(1);
  });

  test('search handles empty results', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.fill('[data-testid="global-search"]', 'xyznonexistent123');
    await page.click('[data-testid="search-submit"]');

    // Verify empty state
    await expect(page.locator('[data-testid="no-results"]')).toBeVisible();
  });
});
