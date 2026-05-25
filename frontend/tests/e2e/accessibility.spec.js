// @ts-check
const { test, expect } = require('@playwright/test');

// Accessibility tests using axe-core
// Note: Requires @axe-core/playwright to be installed
// Run: yarn add -D @axe-core/playwright

test.describe('Accessibility Audit', () => {
  test('homepage meets WCAG 2.1 AA standards', async ({ page }) => {
    await page.goto('/');
    
    // Inject axe-core and run audit
    const results = await page.evaluate(async () => {
      const axe = await import('https://cdn.jsdelivr.net/npm/axe-core@4.8.2/axe.min.js');
      return await axe.default.run(document, {
        runOnly: {
          type: 'tag',
          values: ['wcag2aa']
        }
      });
    });
    
    expect(results.violations.length).toBe(0);
  });

  test('login page is accessible', async ({ page }) => {
    await page.goto('/login');
    
    const results = await page.evaluate(async () => {
      const axe = await import('https://cdn.jsdelivr.net/npm/axe-core@4.8.2/axe.min.js');
      return await axe.default.run(document, {
        runOnly: { type: 'tag', values: ['wcag2aa'] }
      });
    });
    
    expect(results.violations.length).toBe(0);
  });

  test('feed page is keyboard navigable', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Test keyboard navigation
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');

    // Should be able to navigate with keyboard
    await expect(page.locator(':focus')).toBeVisible();
  });

  test('all images have alt text', async ({ page }) => {
    await page.goto('/feed');
    
    const images = await page.locator('img').all();
    for (const img of images) {
      const alt = await img.getAttribute('alt');
      expect(alt).not.toBeNull();
    }
  });

  test('form inputs have labels', async ({ page }) => {
    await page.goto('/login');
    
    const inputs = await page.locator('input:not([type="hidden"])').all();
    for (const input of inputs) {
      const id = await input.getAttribute('id');
      if (id) {
        const label = await page.locator(`label[for="${id}"]`).count();
        expect(label).toBeGreaterThan(0);
      }
    }
  });

  test('color contrast meets standards', async ({ page }) => {
    await page.goto('/feed');
    
    const results = await page.evaluate(async () => {
      const axe = await import('https://cdn.jsdelivr.net/npm/axe-core@4.8.2/axe.min.js');
      return await axe.default.run(document, {
        rules: [
          {
            id: 'color-contrast',
            enabled: true
          }
        ]
      });
    });
    
    expect(results.violations.length).toBe(0);
  });
});
