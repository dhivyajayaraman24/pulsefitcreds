import { expect, test } from '@playwright/test';

import {
  expectSignInPage,
  runPreviewDb,
  scenarioSeed,
  signInWithPreviewCredentials,
} from '../../support/preview';

test(
  'Preview operator seed is repeatable and protects signed-out pages',
  { tag: ['@FEAT-000', '@FAC-002'] },
  async ({ page }) => {
    let firstSeed: Record<string, string>;
    let secondSeed: Record<string, string>;
    let firstSnapshot: Record<string, string | null>;
    let secondSnapshot: Record<string, string | null>;

    await test.step('Given a fresh preview database with initial login seeding enabled', async () => {
      const reset = runPreviewDb('reset');
      expect(reset).toEqual({ status: 'reset' });
    });

    await test.step('When the operator account is seeded twice', async () => {
      firstSeed = runPreviewDb('seed');
      firstSnapshot = runPreviewDb('snapshot');
      secondSeed = runPreviewDb('seed');
      secondSnapshot = runPreviewDb('snapshot');
    });

    await test.step('Then the same operator account remains available without being changed', async () => {
      expect(firstSeed.message).toBe('Initial login account created.');
      expect(secondSeed.message).toBe(
        'Initial login account already exists.',
      );
      expect(firstSnapshot.accountId).toBeTruthy();
      expect(secondSnapshot).toEqual(firstSnapshot);
    });

    await test.step('When the operator signs in with the original runtime credentials', async () => {
      await page.goto('/sign-in');
      await expectSignInPage(page);
      await signInWithPreviewCredentials(page);
    });

    await test.step('Then the operator lands on the role home', async () => {
      const { seed, scenario } = scenarioSeed('FAC-002');
      const account =
        seed.previewAccounts[scenario.previewAccount];

      await expect(page).toHaveURL(account.expectedRoute);
      await expect(
        page.getByRole('heading', { name: account.expectedRoleHome }),
      ).toBeVisible();
    });

    await test.step('When the operator signs out', async () => {
      const logoutResponse = page.waitForResponse((response) => (
        response.url().endsWith('/api/v1/auth/logout')
        && response.request().method() === 'POST'
      ));

      await page.getByRole('button', { name: 'Sign out' }).click();
      await expect(await logoutResponse).toBeOK();
    });

    await test.step('Then the sign-in page is shown', async () => {
      const { seed, scenario } = scenarioSeed('FAC-002');
      const flow =
        seed.navigationFlows[scenario.navigationFlow];

      await expect(page).toHaveURL(flow.signedOutRoute);
      await expectSignInPage(page);
    });

    await test.step('When the signed-out operator opens a protected page', async () => {
      const { seed, scenario } = scenarioSeed('FAC-002');
      const flow =
        seed.navigationFlows[scenario.navigationFlow];

      await page.goto(flow.protectedRouteWhileSignedOut);
    });

    await test.step('Then the operator is returned to sign-in', async () => {
      const { seed, scenario } = scenarioSeed('FAC-002');
      const flow =
        seed.navigationFlows[scenario.navigationFlow];

      await expectSignInPage(page);
      await expect(page).toHaveURL(flow.signedOutRoute);
    });
  },
);
