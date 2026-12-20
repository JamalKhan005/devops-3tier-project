// Headless UI tests. BASE_URL / APP_USER / APP_PASSWORD come from the environment.
const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: '.',
  testMatch: '*.spec.js',
  timeout: 30000,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }], ['junit', { outputFile: 'results/junit.xml' }]],
  use: { baseURL: process.env.BASE_URL || 'http://localhost:8081', headless: true, screenshot: 'only-on-failure', trace: 'retain-on-failure' },
});
