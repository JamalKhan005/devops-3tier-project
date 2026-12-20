const { test, expect } = require('@playwright/test');
const USER = process.env.APP_USER || 'admin';
const PASS = process.env.APP_PASSWORD;

async function login(page) {
  await page.goto('/');
  await page.fill('#username', USER);
  await page.fill('#password', PASS);
  await page.click('#login-btn');
}

test('login with wrong password shows an error', async ({ page }) => {
  await page.goto('/');
  await page.fill('#username', USER);
  await page.fill('#password', 'definitely-wrong');
  await page.click('#login-btn');
  await expect(page.locator('#login-error')).toContainText('Invalid credentials');
});

test('login succeeds and shows the inventory', async ({ page }) => {
  await login(page);
  await expect(page.locator('#app-view')).toBeVisible();
  await expect(page.locator('#whoami')).toContainText(USER);
  await expect(page.locator('#item-list .item').first()).toBeVisible();
});

test('add a car and see it in the list', async ({ page }) => {
  await login(page);
  const name = 'Supra-' + Date.now();
  await page.fill('#item-name', name);
  await page.fill('#item-brand', 'Toyota');
  await page.fill('#item-year', '2023');
  await page.fill('#item-price', '58000');
  await page.click('#add-btn');
  await expect(page.locator('#item-list')).toContainText(name);
});

test('search filters the list', async ({ page }) => {
  await login(page);
  await page.fill('#search', 'porsche');
  await expect(page.locator('#item-list .item')).toHaveCount(1);
});

test('a new user can register and is logged in', async ({ page }) => {
  const user = 'student' + Date.now();
  await page.goto('/');
  await page.click('#tab-register');
  await page.fill('#username', user);
  await page.fill('#password', 'Sup3r-secret-pw');
  await page.click('#login-btn');
  await expect(page.locator('#app-view')).toBeVisible();
  await expect(page.locator('#whoami')).toContainText(user);
});
