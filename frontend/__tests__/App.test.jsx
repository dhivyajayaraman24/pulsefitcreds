import { render, screen } from '@testing-library/react';

import { App } from '../src/main.jsx';

test('renders ready when the preview health request succeeds', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-001 AC-001
   * Verifies React fetches /api/health and renders ready on a 200 ok response.
   */
  const fetchMock = jest.fn().mockResolvedValue({
    ok: true,
    json: jest.fn().mockResolvedValue({ status: 'ok' }),
  });
  global.fetch = fetchMock;

  render(<App />);

  expect(await screen.findByText('Preview ready')).toBeInTheDocument();
  expect(screen.getByTestId('runtime-status')).toHaveTextContent('ready');
  expect(fetchMock).toHaveBeenCalledWith(
    '/api/health',
    expect.objectContaining({
      headers: {
        Accept: 'application/json',
      },
    }),
  );
});

test('renders unavailable when the preview health request fails', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-001 AC-001
   * Verifies React handles unavailable /api/health responses.
   */
  global.fetch = jest.fn().mockResolvedValue({
    ok: false,
    json: jest.fn(),
  });

  render(<App />);

  expect(await screen.findByText('Preview unavailable')).toBeInTheDocument();
  expect(screen.getByTestId('runtime-status')).toHaveTextContent('unavailable');
});
