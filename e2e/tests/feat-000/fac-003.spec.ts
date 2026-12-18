import { expect, test } from '@playwright/test';

import {
  expectSignInPage,
  previewCredentials,
  scenarioSeed,
} from '../../support/preview';

test(
  'Preview credential hint follows display configuration',
  { tag: ['@FEAT-000', '@FAC-003'] },
  async ({ page }) => {
    await test.step('Given the preview sign-in page has credential display enabled', async () => {
      const { seed, scenario } = scenarioSeed('FAC-003');
      const enabled =
        seed.displayConfigurations[scenario.displayConfigurations[0]];

      expect(enabled.showLoginCredentials).toBe(true);
    });

    await test.step('When the operator opens sign-in', async () => {
      await page.goto('/sign-in');
      await expectSignInPage(page);
    });

    await test.step('Then the configured initial email, role, and password are shown as a credential hint', async () => {
      const hint = page.getByLabel('Preview credentials');

      await expect(hint).toBeVisible();
      await expect(hint).toContainText(previewCredentials.email);
      await expect(hint).toContainText(previewCredentials.role);
      await expect(hint).toContainText(previewCredentials.password);
    });

    await test.step('Given the preview sign-in page has credential display disabled', async () => {
      const { seed, scenario } = scenarioSeed('FAC-003');
      const disabled =
        seed.displayConfigurations[scenario.displayConfigurations[1]];

      expect(disabled.showLoginCredentials).toBe(false);
      await page.route('**/api/v1/auth/initial-login', async (route) => {
        await route.fulfill({
          status: 404,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Not found.' }),
        });
      });
    });

    await test.step('When the operator opens sign-in', async () => {
      await page.goto('/sign-in');
      await expectSignInPage(page);
    });

    await test.step('Then sign-in is offered without a credential hint', async () => {
      await expect(
        page.getByRole('button', {
          name: 'Sign in with preview credentials',
        }),
      ).toBeVisible();
      await expect(page.getByLabel('Preview credentials')).toHaveCount(0);
      await expect(page.getByText(previewCredentials.email)).toHaveCount(0);
      await expect(page.getByText(previewCredentials.password)).toHaveCount(0);
    });
  },
);
