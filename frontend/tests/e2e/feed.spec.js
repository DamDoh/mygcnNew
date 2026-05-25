// @ts-check
const { test, expect } = require('@playwright/test');

test.describe('Feed & Posts E2E', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
  });

  test('user can create text post', async ({ page }) => {
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.fill('[data-testid="post-input"]', 'This is a test post from Playwright');
    await page.click('[data-testid="post-submit"]');

    await expect(page.locator('[data-testid="post-card"]')).toHaveCount(1);
    await expect(page.locator('[data-testid="post-content"]')).toContainText('This is a test post');
  });

  test('user can create image post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    const fileInput = page.locator('[data-testid="image-upload"]');
    await fileInput.setInputFiles('test-data/sample-image.jpg');
    await page.fill('[data-testid="post-input"]', 'Image post test');
    await page.click('[data-testid="post-submit"]');

    await expect(page.locator('[data-testid="post-card"]')).toHaveCount(1);
    await expect(page.locator('[data-testid="post-image"]')).toBeVisible();
  });

  test('user can edit post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.fill('[data-testid="post-input"]', 'Original post content');
    await page.click('[data-testid="post-submit"]');

    await page.click('[data-testid="edit-post-button"]');
    await page.fill('[data-testid="edit-input"]', 'Edited post content');
    await page.click('[data-testid="save-edit"]');

    await expect(page.locator('[data-testid="post-content"]')).toContainText('Edited post content');
  });

  test('user can delete post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.fill('[data-testid="post-input"]', 'Post to delete');
    await page.click('[data-testid="post-submit"]');

    await page.click('[data-testid="delete-post-button"]');
    await page.click('[data-testid="confirm-delete"]');

    await expect(page.locator('[data-testid="post-card"]')).toHaveCount(0);
  });

  test('user can like post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    const likeButton = page.locator('[data-testid="like-button"]').first();
    await likeButton.click();

    await expect(likeButton).toHaveAttribute('data-liked', 'true');
  });

  test('user can comment on post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="comment-button"]');
    await page.fill('[data-testid="comment-input"]', 'This is a test comment');
    await page.click('[data-testid="submit-comment"]');

    await expect(page.locator('[data-testid="comment"]')).toContainText('This is a test comment');
  });

  test('user can share post', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.click('[data-testid="share-button"]');
    await page.click('[data-testid="share-to-feed"]');
    await page.fill('[data-testid="share-comment"]', 'Sharing this post');
    await page.click('[data-testid="confirm-share"]');

    await expect(page.locator('[data-testid="shared-post"]')).toBeVisible();
  });

  test('feed pagination works', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password123');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/feed');

    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(1000);

    const posts = await page.locator('[data-testid="post-card"]').count();
    expect(posts).toBeGreaterThan(5);
  });
});
