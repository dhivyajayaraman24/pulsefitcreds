import { expect, test } from '@playwright/test';

import { scenarioSeed } from '../../support/preview';

test(
  'Preview home confirms backend readiness',
  { tag: ['@FEAT-000', '@FAC-001'] },
  async ({ page }) => {
    let healthResponse: {
      status: number;
      body: unknown;
    };

    await test.step('Given the preview application is open on the home page', async () => {
      await page.goto('/');
      await expect(page).toHaveURL('/');
    });

    await test.step('When the home page checks backend readiness', async () => {
      healthResponse = await page.evaluate(async () => {
        const response = await fetch('/api/health', {
          headers: { Accept: 'application/json' },
        });

        return {
          status: response.status,
          body: await response.json(),
        };
      });
    });

    await test.step('Then the backend health resource reports that the service is ready', async () => {
      const { seed, scenario } = scenarioSeed('FAC-001');
      const expected =
        seed.healthResponses[scenario.healthResponse];

      expect(healthResponse.status).toBe(expected.statusCode);
      expect(healthResponse.body).toEqual(expected.body);
    });
  },
);
