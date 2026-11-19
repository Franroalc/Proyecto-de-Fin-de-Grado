import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  outputDir: '../../output/playwright',
  use: { baseURL: 'http://127.0.0.1:18765', acceptDownloads: true },
  webServer: {
    command: 'python -m app.backend.server --port 18765',
    cwd: '../..',
    url: 'http://127.0.0.1:18765/api/health',
  },
});
