import { fireEvent, render, screen, waitFor } from '@testing-library/react';

import { SessionProvider } from './SessionProvider.jsx';
import { SignIn } from './SignIn.jsx';

const managerAccount = {
  accountId: 'acct_manager',
  allowedBranches: [],
  csrfToken: 'csrf-token',
  defaultRoute: '/management/reports',
  displayName: 'Morgan Manager',
  role: 'manager',
};

function renderSignIn(props = {}) {
  const defaultProps = {
    onAuthenticated: jest.fn(),
    onManagedSignIn: jest.fn(),
    onToggleTheme: jest.fn(),
    theme: 'light',
  };

  return {
    ...defaultProps,
    ...props,
    view: render(
      <SessionProvider>
        <SignIn {...defaultProps} {...props} />
      </SessionProvider>,
    ),
  };
}

beforeEach(() => {
  jest.restoreAllMocks();
});

test('submits preview credentials through relative API calls with a hint', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-005 AC-009
   * Verifies SignIn loads the optional preview hint from /api, posts
   * runtime-entered credentials to /api/v1/auth/login, and calls the
   * authenticated route callback from the refreshed /me account.
   */
  let meCalls = 0;
  const fetchMock = jest.fn((path) => {
    if (path === '/api/v1/me') {
      meCalls += 1;

      if (meCalls === 1) {
        return Promise.resolve({ ok: false, status: 401, json: jest.fn() });
      }

      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue(managerAccount),
      });
    }

    if (path === '/api/v1/auth/initial-login') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({
          email: 'manager@example.test',
          password: 'ephemeral-preview-password',
          role: 'manager',
        }),
      });
    }

    if (path === '/api/v1/auth/login') {
      return Promise.resolve({
        ok: true,
        json: jest.fn().mockResolvedValue({
          accountId: 'acct_manager',
          csrfToken: 'login-csrf',
          defaultRoute: '/management/reports',
        }),
      });
    }

    return Promise.resolve({ ok: false, status: 404, json: jest.fn() });
  });
  global.fetch = fetchMock;
  const onAuthenticated = jest.fn();

  renderSignIn({ onAuthenticated });

  expect(await screen.findByText('manager@example.test')).toBeInTheDocument();
  expect(screen.getByText('ephemeral-preview-password')).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'manager@example.test' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'ephemeral-preview-password' },
  });
  fireEvent.click(screen.getByRole('button', {
    name: 'Sign in with preview credentials',
  }));

  await waitFor(() => {
    expect(onAuthenticated).toHaveBeenCalledWith('/management/reports');
  });
  expect(fetchMock).toHaveBeenCalledWith(
    '/api/v1/auth/login',
    expect.objectContaining({
      body: JSON.stringify({
        email: 'manager@example.test',
        password: 'ephemeral-preview-password',
      }),
      credentials: 'same-origin',
      method: 'POST',
    }),
  );
  const allRequestsRelative = fetchMock.mock.calls.every(
    ([path]) => path.startsWith('/api/'),
  );
  expect(allRequestsRelative).toBe(true);
});

test('keeps credential hint hidden and reports invalid preview sign-in', async () => {
  /**
   * run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-005 AC-009
   * Verifies SignIn treats missing preview hints as optional and shows the
   * signed-out invalid-credential state without provider navigation.
   */
  const fetchMock = jest.fn((path) => {
    if (
      path === '/api/v1/me'
      || path === '/api/v1/auth/initial-login'
      || path === '/api/v1/auth/login'
    ) {
      return Promise.resolve({ ok: false, status: 401, json: jest.fn() });
    }

    return Promise.resolve({ ok: false, status: 404, json: jest.fn() });
  });
  global.fetch = fetchMock;
  const onAuthenticated = jest.fn();
  const onManagedSignIn = jest.fn();

  renderSignIn({ onAuthenticated, onManagedSignIn });

  expect(
    await screen.findByRole('heading', { name: 'Sign in' }),
  ).toBeInTheDocument();
  await waitFor(() => {
    expect(screen.queryByLabelText('Preview credentials')).toBeNull();
  });

  fireEvent.click(screen.getByRole('button', {
    name: 'Continue with managed sign-in',
  }));
  expect(onManagedSignIn).toHaveBeenCalledTimes(1);

  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'member@example.test' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'wrong-password' },
  });
  fireEvent.click(screen.getByRole('button', {
    name: 'Sign in with preview credentials',
  }));

  const invalidMessage = await screen.findByText('Invalid email or password.');
  expect(invalidMessage).toBeInTheDocument();
  expect(onAuthenticated).not.toHaveBeenCalled();
});
