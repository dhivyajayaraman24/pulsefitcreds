import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

const HEALTH_ENDPOINT = '/api/health';

const statusCopy = {
  checking: {
    label: 'Checking preview runtime',
    detail: 'Waiting for the API process to answer.',
  },
  ready: {
    label: 'Preview ready',
    detail: 'React reached FastAPI through /api/health.',
  },
  unavailable: {
    label: 'Preview unavailable',
    detail: 'Start the API process and refresh this page.',
  },
};

export function App() {
  const [previewStatus, setPreviewStatus] = useState('checking');

  useEffect(() => {
    const controller = new AbortController();

    async function checkHealth() {
      try {
        const response = await fetch(HEALTH_ENDPOINT, {
          signal: controller.signal,
          headers: {
            Accept: 'application/json',
          },
        });

        if (!response.ok) {
          setPreviewStatus('unavailable');
          return;
        }

        const payload = await response.json();
        setPreviewStatus(payload.status === 'ok' ? 'ready' : 'unavailable');
      } catch {
        if (!controller.signal.aborted) {
          setPreviewStatus('unavailable');
        }
      }
    }

    checkHealth();

    return () => {
      controller.abort();
    };
  }, []);

  const currentStatus = statusCopy[previewStatus];

  return (
    <main style={styles.page}>
      <section style={styles.panel} aria-live="polite">
        <p style={styles.eyebrow}>PulseFitCreds</p>
        <h1 style={styles.heading}>{currentStatus.label}</h1>
        <p style={styles.copy}>{currentStatus.detail}</p>
        <span data-testid="runtime-status" style={styles.badge}>
          {previewStatus}
        </span>
      </section>
    </main>
  );
}

const styles = {
  page: {
    alignItems: 'center',
    background: '#f7f8fb',
    color: '#172033',
    display: 'flex',
    fontFamily:
      'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif',
    justifyContent: 'center',
    minHeight: '100vh',
    padding: '24px',
  },
  panel: {
    background: '#ffffff',
    border: '1px solid #dde3ee',
    borderRadius: '8px',
    boxShadow: '0 16px 40px rgb(23 32 51 / 8%)',
    maxWidth: '520px',
    padding: '32px',
    width: '100%',
  },
  eyebrow: {
    color: '#47607f',
    fontSize: '0.8rem',
    fontWeight: 700,
    letterSpacing: 0,
    margin: '0 0 12px',
    textTransform: 'uppercase',
  },
  heading: {
    fontSize: '2.5rem',
    lineHeight: 1.05,
    margin: '0 0 16px',
  },
  copy: {
    color: '#40516a',
    fontSize: '1rem',
    lineHeight: 1.6,
    margin: '0 0 24px',
  },
  badge: {
    background: '#e8f5ee',
    border: '1px solid #b8dfca',
    borderRadius: '999px',
    color: '#17633a',
    display: 'inline-flex',
    fontSize: '0.88rem',
    fontWeight: 700,
    padding: '8px 12px',
  },
};

const rootElement = document.getElementById('root');

if (rootElement) {
  createRoot(rootElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
