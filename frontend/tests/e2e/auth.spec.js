// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display landing page with login/register links', async ({ page }) => {
    await expect(page).toHaveURL('/');
    await expect(page.locator('a[href="/login"]')).toBeVisible();
    await expect(page.locator('a[href="/register"]')).toBeVisible();
  });

  test('should navigate to login page', async ({ page }) => {
    await page.click('a[href="/login"]');
    await expect(page).toHaveURL('/login');
    await expect(page.locator('h1')).toContainText('Sign In');
  });

  test('should navigate to register page', async ({ page }) => {
    await page.click('a[href="/register"]');
    await expect(page).toHaveURL('/register');
    await expect(page.locator('h1')).toContainText('Create Account');
  });

  test('should register new user', async ({ page }) => {
    await page.click('a[href="/register"]');
    
    // Fill registration form
    await page.fill('input[name="full_name"]', 'Test User');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.fill('input[name="password_confirm"]', 'TestPass123!');
    await page.click('button[type="submit"]');
    
    // Should redirect to onboarding or profile completion
    await expect(page).not.toHaveURL('/register');
  });

  test('should login existing user', async ({ page }) => {
    await page.click('a[href="/login"]');
    
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button[type="submit"]');
    
    // Should redirect to feed or onboarding
    await expect(page).not.toHaveURL('/login');
    await expect(page.locator('text=Welcome')).toBeVisible({ timeout: 10000 });
  });

  test('should show error for invalid credentials', async ({ page }) => {
    await page.click('a[href="/login"]');
    
    await page.fill('input[name="email"]', 'wrong@example.com');
    await page.fill('input[name="password"]', 'wrongpass');
    await page.click('button[type="submit"]');
    
    await expect(page.locator('.error')).toContainText('Invalid credentials');
  });

  test('should logout', async ({ page }) => {
    // First login (assume test user exists)
    await page.click('a[href="/login"]');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button[type="submit"]');
    
    await expect(page).not.toHaveURL('/login');
    
    // Click profile menu and logout
    await page.click('[data-testid="nav-profile-menu"]');
    await page.click('text=Logout');
    
    // Should be back on landing page
    await expect(page).toHaveURL('/');
    await expect(page.locator('a[href="/login"]')).toBeVisible();
  });
});
