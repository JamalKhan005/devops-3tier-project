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
  await expect(page.locator('#login-error')).toContainText('Wrong password (deliberately broken for demo)');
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

async function addCar(page, name) {
  await page.fill('#item-name', name);
  await page.fill('#item-brand', 'Mazda');
  await page.fill('#item-price', '30000');
  await page.click('#add-btn');
  await expect(page.locator('#item-list')).toContainText(name);
}
const row = (page, name) => page.locator('#item-list .item', { hasText: name });

test('change the status of a car from the list', async ({ page }) => {
  await login(page);
  const name = 'Status-' + Date.now();
  await addCar(page, name);
  await row(page, name).locator('select[data-act=status]').selectOption('sold');
  await expect(row(page, name).locator('select[data-act=status]')).toHaveValue('sold');
});

test('edit a car', async ({ page }) => {
  await login(page);
  const name = 'Edit-' + Date.now();
  await addCar(page, name);
  await row(page, name).locator('[data-act=edit]').click();
  await expect(page.locator('#form-title')).toHaveText('Edit car');
  await page.fill('#item-price', '45500');
  await page.click('#add-btn');
  await expect(row(page, name)).toContainText('$45,500');
  await expect(page.locator('#form-title')).toHaveText('Add a car');
});

test('delete a car', async ({ page }) => {
  await login(page);
  const name = 'Delete-' + Date.now();
  await addCar(page, name);
  page.once('dialog', (d) => d.accept());
  await row(page, name).locator('[data-act=delete]').click();
  await expect(page.locator('#item-list')).not.toContainText(name);
});

test('add-car form stays inside its card', async ({ page }) => {
  await login(page);
  await expect(page.locator('#add-btn')).toBeVisible();
  const card = await page.locator('#item-form').boundingBox();
  const btn = await page.locator('#add-btn').boundingBox();
  expect(btn.x + btn.width).toBeLessThanOrEqual(card.x + card.width + 1);
});
