import { fireEvent, render, screen, waitFor } from '@testing-library/react';

import { App } from '../src/main.jsx';

const memberAccount = {
  accountId: 'acct_member',
  allowedBranches: [],
  csrfToken: 'csrf-token',
  defaultRoute: '/member/membership',
  displayName: 'Mina Member',
  role: 'member',
};

beforeEach(() => {
  window.history.replaceState({}, '', '/');
  window.localStorage.clear();
});

test('submits preview credentials and routes to the /me default home', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-004 AC-007
   * Verifies preview form submission posts to /api/v1/auth/login then uses
   * /api/v1/me as the source for the role home route.
   */
  const fetchMock = jest.fn((path) => {
    if (path === '/api/v1/me' && fetchMock.mock.calls.length === 1) {
      return Promise.resolve({ ok: false, status: 401, json: jest.fn() });
    }

    if (path === '/api/v1/auth/initial-login') {
      return Promise.resolve({ ok: false, status: 404, json: jest.fn() });
    }

    if (path === '/api/v1/auth/login') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({
          accountId: 'acct_member',
          csrfToken: 'login-csrf',
          defaultRoute: '/staff/verification',
        }),
      });
    }

    return Promise.resolve({
      ok: true,
      json: jest.fn().mockResolvedValue(memberAccount),
    });
  });
  global.fetch = fetchMock;

  render(<App />);

  fireEvent.change(await screen.findByLabelText('Email'), {
    target: { value: 'member@example.test' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'correct-password' },
  });
  fireEvent.click(screen.getByRole('button', {
    name: 'Sign in with preview credentials',
  }));

  expect(await screen.findByText('Member home')).toBeInTheDocument();
  expect(window.location.pathname).toBe('/member/membership');
  expect(fetchMock).toHaveBeenCalledWith(
    '/api/v1/auth/login',
    expect.objectContaining({
      body: JSON.stringify({
        email: 'member@example.test',
        password: 'correct-password',
      }),
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      method: 'POST',
    }),
  );
});

test('requires sign-in for deep links, logs out to sign-in, and gates hints', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-004 AC-008
   * Verifies signed-out deep links render sign-in, logout clears local session,
   * and preview credential hints render only from enabled backend responses.
   */
  window.history.replaceState({}, '', '/staff/verification');
  const fetchMock = jest.fn((path) => {
    if (path === '/api/v1/me' && fetchMock.mock.calls.length === 1) {
      return Promise.resolve({ ok: false, status: 401, json: jest.fn() });
    }

    if (path === '/api/v1/auth/initial-login') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({
          email: 'desk@example.test',
          password: 'preview-secret',
          role: 'desk',
        }),
      });
    }

    if (path === '/api/v1/auth/login') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({
          accountId: 'acct_desk',
          csrfToken: 'login-csrf',
          defaultRoute: '/staff/verification',
        }),
      });
    }

    if (path === '/api/v1/auth/logout') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({ signedOut: true }),
      });
    }

    return Promise.resolve({
      ok: true,
      json: jest.fn().mockResolvedValue({
        ...memberAccount,
        defaultRoute: '/staff/verification',
        displayName: 'Dev Desk',
        role: 'desk',
      }),
    });
  });
  global.fetch = fetchMock;

  render(<App />);

  expect(
    await screen.findByRole('heading', { name: 'Sign in' }),
  ).toBeInTheDocument();
  expect(await screen.findByText('desk@example.test')).toBeInTheDocument();
  expect(screen.getByText('preview-secret')).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'desk@example.test' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'preview-secret' },
  });
  fireEvent.click(screen.getByRole('button', {
    name: 'Sign in with preview credentials',
  }));

  expect(await screen.findByText('Desk home')).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));

  await waitFor(() => {
    expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
  });
  expect(window.location.pathname).toBe('/sign-in');
  expect(fetchMock).toHaveBeenCalledWith(
    '/api/v1/auth/logout',
    expect.objectContaining({
      headers: expect.objectContaining({
        'x-csrf-token': 'csrf-token',
      }),
      method: 'POST',
    }),
  );
});
