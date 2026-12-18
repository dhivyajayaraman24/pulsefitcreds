import { expect, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const supportDir = path.dirname(fileURLToPath(import.meta.url));
const e2eRoot = path.resolve(supportDir, '..');
const projectRoot = path.resolve(e2eRoot, '..');
const databasePath = path.join(e2eRoot, '.tmp', 'preview.sqlite3');

export const previewCredentials = {
  email: 'operator.preview@example.com',
  password: 'PreviewPassw0rd!',
  role: 'manager',
};

export function loadFoundationSeed() {
  const seedPath = path.join(
    e2eRoot,
    'fixtures',
    'feat-000-foundation.seed.json',
  );
  return JSON.parse(fs.readFileSync(seedPath, 'utf8'));
}

export function scenarioSeed(facId: string) {
  const seed = loadFoundationSeed();
  return {
    seed,
    scenario: seed.scenarios[facId],
  };
}

export function backendEnv() {
  return {
    ...process.env,
    APP_ENV: 'preview',
    DATABASE_URL: `sqlite+aiosqlite:///${databasePath}`,
    PREVIEW_AUTH_ENABLED: 'true',
    SEED_INITIAL_LOGIN: 'true',
    SEED_ADMIN_EMAIL: previewCredentials.email,
    SEED_ADMIN_PASSWORD: previewCredentials.password,
    SEED_ADMIN_ROLE: previewCredentials.role,
    SEED_ADMIN_FORCE_RESET: 'false',
    SESSION_COOKIE_SECURE: 'false',
    SESSION_SECRET: 'playwright-preview-session-secret',
    SHOW_LOGIN_CREDENTIALS: 'true',
    PYTHONPATH: path.join(projectRoot, 'backend'),
  };
}

export function runPreviewDb(command: 'reset' | 'seed' | 'snapshot') {
  const output = execFileSync(
    path.join(e2eRoot, '.tmp', 'backend-venv', 'bin', 'python'),
    [path.join(e2eRoot, 'support', 'preview_db.py'), command],
    {
      cwd: projectRoot,
      env: backendEnv(),
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    },
  );

  return JSON.parse(output);
}

export async function expectSignInPage(page: Page) {
  await expect(
    page.getByRole('heading', { name: 'Sign in' }),
  ).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Continue with managed sign-in' }),
  ).toBeVisible();
  await expect(page.getByLabel('Email')).toBeVisible();
  await expect(page.getByLabel('Password')).toBeVisible();
}

export async function signInWithPreviewCredentials(page: Page) {
  await page.getByLabel('Email').fill(previewCredentials.email);
  await page.getByLabel('Password').fill(previewCredentials.password);
  await page
    .getByRole('button', { name: 'Sign in with preview credentials' })
    .click();
}
