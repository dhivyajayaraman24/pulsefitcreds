import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

import { SessionProvider } from './auth/SessionProvider.jsx';
import { AppRoutes } from './routes.jsx';
import './styles/tokens.css';

function getStoredTheme() {
  return window.localStorage.getItem('pulsefit-theme') === 'dark'
    ? 'dark'
    : 'light';
}

export function App() {
  const [theme, setTheme] = useState(getStoredTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem('pulsefit-theme', theme);
  }, [theme]);

  return (
    <SessionProvider>
      <AppRoutes
        onToggleTheme={() => {
          setTheme((currentTheme) => (
            currentTheme === 'dark' ? 'light' : 'dark'
          ));
        }}
        theme={theme}
      />
    </SessionProvider>
  );
}

const rootElement = document.getElementById('root');

if (rootElement) {
  createRoot(rootElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
