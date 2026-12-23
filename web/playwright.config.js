import { defineConfig, devices } from '@playwright/test';

const sitio = process.env.CERROJO_SITIO;
export default defineConfig({
  testDir: '.',
  timeout: 60_000,
  fullyParallel: true,
  reporter: 'list',
  use: { baseURL: sitio ?? 'http://127.0.0.1:4353/' },
  webServer: sitio ? undefined : { command: 'npx http-server ../sitio -a 127.0.0.1 -p 4353 -c-1 -s', url: 'http://127.0.0.1:4353/' },
  projects: [
    { name: 'chrome', use: { ...devices['Desktop Chrome'], channel: process.env.CI ? undefined : 'chrome' } },
    { name: 'firefox', use: devices['Desktop Firefox'] },
    { name: 'iphone', use: devices['iPhone 15'] },
  ],
});
