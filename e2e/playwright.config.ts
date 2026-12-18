import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const e2eRoot = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(e2eRoot, '..');
const databasePath = path.join(e2eRoot, '.tmp', 'preview.sqlite3');
const databaseUrl = `sqlite+aiosqlite:///${databasePath}`;

const backendEnv = {
  APP_ENV: 'preview',
  DATABASE_URL: databaseUrl,
  PREVIEW_AUTH_ENABLED: 'true',
  SEED_INITIAL_LOGIN: 'true',
  SEED_ADMIN_EMAIL: 'operator.preview@example.com',
  SEED_ADMIN_PASSWORD: 'PreviewPassw0rd!',
  SEED_ADMIN_ROLE: 'manager',
  SEED_ADMIN_FORCE_RESET: 'false',
  SESSION_COOKIE_SECURE: 'false',
  SESSION_SECRET: 'playwright-preview-session-secret',
  SHOW_LOGIN_CREDENTIALS: 'true',
  PYTHONPATH: path.join(rootDir, 'backend'),
};

export default defineConfig({
  testDir: './tests',
  workers: 1,
  fullyParallel: false,
  retries: 0,
  use: {
    baseURL: 'http://127.0.0.1:5173',
    headless: true,
    trace: 'on',
    screenshot: 'on',
    video: 'on',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: [
    {
      command: [
        'python3 -m venv e2e/.tmp/backend-venv',
        '. e2e/.tmp/backend-venv/bin/activate',
        'python -m pip install -r backend/requirements.txt',
        'python e2e/support/preview_db.py reset',
        'uvicorn api.main:app --host 127.0.0.1 --port 8000',
      ].join(' && '),
      cwd: rootDir,
      env: backendEnv,
      url: 'http://127.0.0.1:8000/api/health',
      reuseExistingServer: false,
      timeout: 180000,
    },
    {
      command: [
        'npm install --prefix frontend',
        'npm run --prefix frontend dev -- --host 127.0.0.1 --port 5173',
      ].join(' && '),
      cwd: rootDir,
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: false,
      timeout: 180000,
    },
  ],
});
