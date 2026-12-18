import { useEffect, useId, useState } from 'react';

import { getInitialLoginHint } from '../api/client.js';
import { useSession } from './SessionProvider.jsx';

const signInCopy = {
  idle: '',
  invalid: 'Invalid email or password.',
  unavailable: 'Sign-in is unavailable right now.',
};

export function SignIn({ onAuthenticated, onManagedSignIn, theme, onToggleTheme }) {
  const emailId = useId();
  const passwordId = useId();
  const [credentials, setCredentials] = useState({ email: '', password: '' });
  const [hint, setHint] = useState(null);
  const [status, setStatus] = useState('idle');
  const { signIn } = useSession();

  useEffect(() => {
    let isActive = true;

    async function loadHint() {
      try {
        const previewHint = await getInitialLoginHint();

        if (isActive) {
          setHint(previewHint);
        }
      } catch {
        if (isActive) {
          setHint(null);
        }
      }
    }

    loadHint();

    return () => {
      isActive = false;
    };
  }, []);

  function updateField(event) {
    const { name, value } = event.target;
    setCredentials((current) => ({
      ...current,
      [name]: value,
    }));
  }

  async function submitPreviewSignIn(event) {
    event.preventDefault();
    setStatus('sending');

    try {
      const account = await signIn(credentials);
      setStatus('idle');
      onAuthenticated(account.defaultRoute);
    } catch (error) {
      setStatus(error.status === 401 ? 'invalid' : 'unavailable');
    }
  }

  const isSending = status === 'sending';
  const helperMessage = signInCopy[status];

  return (
    <main className="signin-page">
      <section className="signin-panel" aria-labelledby="signin-heading">
        <div className="signin-topline">
          <p className="brand-mark">PulseFitCreds</p>
          <button className="theme-button" type="button" onClick={onToggleTheme}>
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>
        <h1 id="signin-heading">Sign in</h1>
        <p className="signin-intro">
          Continue with managed identity or use approved preview credentials.
        </p>
        <button
          className="managed-button"
          type="button"
          onClick={onManagedSignIn}
        >
          Continue with managed sign-in
        </button>
        <form className="preview-form" onSubmit={submitPreviewSignIn}>
          <div className="field-group">
            <label htmlFor={emailId}>Email</label>
            <input
              id={emailId}
              autoComplete="email"
              name="email"
              onChange={updateField}
              required
              type="email"
              value={credentials.email}
            />
          </div>
          <div className="field-group">
            <label htmlFor={passwordId}>Password</label>
            <input
              id={passwordId}
              autoComplete="current-password"
              name="password"
              onChange={updateField}
              required
              type="password"
              value={credentials.password}
            />
          </div>
          {hint ? (
            <aside className="credential-hint" aria-label="Preview credentials">
              <span>{hint.role}</span>
              <strong>{hint.email}</strong>
              <code>{hint.password}</code>
            </aside>
          ) : null}
          <button className="submit-button" disabled={isSending} type="submit">
            {isSending ? 'Signing in' : 'Sign in with preview credentials'}
          </button>
          {helperMessage ? (
            <p className="form-message" role="status">
              {helperMessage}
            </p>
          ) : null}
        </form>
      </section>
    </main>
  );
}
