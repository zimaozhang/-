import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:3000';

test.describe('DoneAI Primary Demo Journey', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(BASE_URL);
    await page.evaluate(() => indexedDB.deleteDatabase('doneai_projects'));
  });

  test('complete journey: create plan → view map → evaluate → replan → delete', async ({ page }) => {
    test.setTimeout(120000);

    // 1. Landing page
    await page.goto(BASE_URL);
    await expect(page.getByRole('heading', { name: /DoneAI/i })).toBeVisible();

    // 2. Navigate to create
    await page.getByRole('link', { name: /start a project/i }).click();
    await page.waitForURL(/\/create/);

    // 3. Enter goal and submit
    await page.waitForSelector('textarea', { timeout: 5000 });
    await page.locator('textarea').fill('Build a personal portfolio site');
    await page.locator('button[type="submit"]').click();

    // 4. Wait for project page (generation completes)
    await page.waitForURL(/\/project\//, { timeout: 90000 });
    await expect(page.getByText(/progress/i)).toBeVisible({ timeout: 10000 });

    // 5. Navigate to task
    await page.getByRole('link', { name: /today/i }).click();
    await expect(page.getByRole('button', { name: /start/i })).toBeVisible({ timeout: 5000 });

    // 6. Start task
    await page.getByRole('button', { name: /start/i }).click();
    await page.waitForSelector('textarea', { timeout: 3000 });
    await page.locator('textarea').fill('Set up the project with HTML, CSS, and deployed to Pages.');
    await page.getByRole('button', { name: /submit/i }).click();
    await expect(page.getByText(/passed|revision/i)).toBeVisible({ timeout: 15000 });

    // 7. Navigate back and replan
    await page.getByRole('link', { name: /project/i }).click();
    await page.getByRole('button', { name: /adjust/i }).click();
    await page.getByRole('button', { name: /less time/i }).click();
    await expect(page.getByText(/unchanged|added|changed|removed/i)).toBeVisible({ timeout: 15000 });
    await page.getByRole('button', { name: /apply changes/i }).click();

    // 8. Reload and verify persistence
    await page.reload();
    await expect(page.getByText(/progress/i)).toBeVisible({ timeout: 5000 });

    // 9. Delete
    page.on('dialog', (d) => d.accept());
    await page.getByRole('button', { name: /delete project/i }).click();
    await page.waitForURL(BASE_URL);
  });

  test('mobile viewport renders correctly', async ({ page }) => {
    test.setTimeout(30000);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(BASE_URL);
    await expect(page.getByRole('heading', { name: /DoneAI/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /start a project/i })).toBeVisible();
  });

  test('accessibility: keyboard navigation', async ({ page }) => {
    test.setTimeout(15000);
    await page.goto(BASE_URL);
    await page.keyboard.press('Tab');
    const focused = page.locator(':focus');
    await expect(focused).toBeVisible({ timeout: 3000 });
  });
});
