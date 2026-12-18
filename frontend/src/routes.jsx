import { useEffect, useState } from 'react';

import { SignIn } from './auth/SignIn.jsx';
import { useSession } from './auth/SessionProvider.jsx';

const roleHomes = {
  member: {
    label: 'Member home',
    path: '/member/membership',
    summary: 'Membership details and gym access will land here.',
  },
  desk: {
    label: 'Desk home',
    path: '/staff/verification',
    summary: 'Front desk verification workflows will land here.',
  },
  trainer: {
    label: 'Trainer home',
    path: '/staff/assigned-classes',
    summary: 'Assigned classes and member coaching views will land here.',
  },
  manager: {
    label: 'Manager home',
    path: '/management/reports',
    summary: 'Branch reporting and operations views will land here.',
  },
};

function getCurrentPath() {
  return `${window.location.pathname}${window.location.search}${window.location.hash}`;
}

function navigateTo(path, options = {}) {
  if (options.replace) {
    window.history.replaceState({}, '', path);
  } else {
    window.history.pushState({}, '', path);
  }

  window.dispatchEvent(new Event('popstate'));
}

function LoadingScreen() {
  return (
    <main className="shell-page">
      <section className="status-panel" aria-live="polite">
        <p className="brand-mark">PulseFitCreds</p>
        <h1>Opening secure preview</h1>
      </section>
    </main>
  );
}

function UnavailableScreen({ onRetry }) {
  return (
    <main className="shell-page">
      <section className="status-panel" aria-live="polite">
        <p className="brand-mark">PulseFitCreds</p>
        <h1>Session unavailable</h1>
        <p>We could not confirm your session. Try again in a moment.</p>
        <button className="secondary-button" type="button" onClick={onRetry}>
          Retry
        </button>
      </section>
    </main>
  );
}

function RoleHome({ account, onSignOut, theme, onToggleTheme }) {
  const home = roleHomes[account.role] ?? roleHomes.member;

  return (
    <main className="shell-page">
      <section className="role-shell" aria-labelledby="role-home-heading">
        <header className="shell-header">
          <div>
            <p className="brand-mark">PulseFitCreds</p>
            <h1 id="role-home-heading">{home.label}</h1>
          </div>
          <div className="shell-actions">
            <button className="theme-button" type="button" onClick={onToggleTheme}>
              {theme === 'dark' ? 'Light' : 'Dark'}
            </button>
            <button className="secondary-button" type="button" onClick={onSignOut}>
              Sign out
            </button>
          </div>
        </header>
        <div className="shell-body">
          <p className="account-name">{account.displayName}</p>
          <p>{home.summary}</p>
          <span className="route-badge">{home.path}</span>
        </div>
      </section>
    </main>
  );
}

export function AppRoutes({ theme, onToggleTheme }) {
  const [path, setPath] = useState(getCurrentPath);
  const { account, status, signOut } = useSession();

  useEffect(() => {
    function syncPath() {
      setPath(getCurrentPath());
    }

    window.addEventListener('popstate', syncPath);

    return () => {
      window.removeEventListener('popstate', syncPath);
    };
  }, []);

  useEffect(() => {
    if (status === 'authenticated' && path === '/') {
      navigateTo(account.defaultRoute, { replace: true });
    }
  }, [account, path, status]);

  async function handleSignOut() {
    await signOut();
    navigateTo('/sign-in', { replace: true });
  }

  if (status === 'checking') {
    return <LoadingScreen />;
  }

  if (status === 'unavailable') {
    return (
      <UnavailableScreen
        onRetry={() => {
          window.location.reload();
        }}
      />
    );
  }

  if (status === 'unauthenticated') {
    return (
      <SignIn
        onAuthenticated={(defaultRoute) => {
          navigateTo(defaultRoute, { replace: true });
        }}
        onManagedSignIn={() => {
          window.location.assign('/api/v1/auth/sign-in');
        }}
        onToggleTheme={onToggleTheme}
        theme={theme}
      />
    );
  }

  return (
    <RoleHome
      account={account}
      onSignOut={handleSignOut}
      onToggleTheme={onToggleTheme}
      theme={theme}
    />
  );
}
