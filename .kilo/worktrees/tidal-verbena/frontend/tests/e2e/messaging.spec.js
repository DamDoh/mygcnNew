// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Direct Messaging E2E', () => {
  test('user can send direct message', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    // Navigate to messages
    await page.click('[data-testid="messages-nav"]');
    await expect(page).toHaveURL('/messages');

    // Start new conversation
    await page.click('[data-testid="new-message-button"]');
    await page.fill('[data-testid="recipient-search"]', 'friend@example.com');
    await page.click('[data-testid="recipient-option"]');
    await page.fill('[data-testid="message-input"]', 'Hello from Playwright!');
    await page.click('[data-testid="send-message"]');

    // Verify message sent
    await expect(page.locator('[data-testid="message-bubble"]')).toContainText('Hello from Playwright!');
  });

  test('user can view conversation list', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="messages-nav"]');
    await expect(page).toHaveURL('/messages');

    // Verify conversation list
    const conversations = await page.locator('[data-testid="conversation-item"]').count();
    expect(conversations).toBeGreaterThan(0);
  });

  test('user can send media in message', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="messages-nav"]');
    await page.click('[data-testid="conversation-item"]');

    // Upload image
    const fileInput = page.locator('[data-testid="media-upload"]');
    await fileInput.setInputFiles('test-data/sample-image.jpg');
    await page.click('[data-testid="send-message"]');

    // Verify image sent
    await expect(page.locator('[data-testid="message-image"]')).toBeVisible();
  });

  test('real-time message delivery', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="messages-nav"]');
    await page.click('[data-testid="conversation-item"]');

    // Wait for real-time message
    await page.waitForTimeout(2000);
    await expect(page.locator('[data-testid="message-bubble"]').last()).toBeVisible();
  });
});
