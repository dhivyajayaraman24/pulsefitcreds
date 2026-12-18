import {
  createContext,
  useContext,
  useEffect,
  useState,
} from 'react';

import {
  getCurrentAccount,
  loginWithPassword,
  logoutSession,
} from '../api/client.js';

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [sessionState, setSessionState] = useState({
    account: null,
    status: 'checking',
  });

  useEffect(() => {
    let isActive = true;

    async function loadSession() {
      try {
        const account = await getCurrentAccount();

        if (isActive) {
          setSessionState({ account, status: 'authenticated' });
        }
      } catch (error) {
        if (isActive) {
          setSessionState({
            account: null,
            status: error.status === 401 ? 'unauthenticated' : 'unavailable',
          });
        }
      }
    }

    loadSession();

    return () => {
      isActive = false;
    };
  }, []);

  async function signIn({ email, password }) {
    await loginWithPassword({ email, password });
    const account = await getCurrentAccount();
    setSessionState({ account, status: 'authenticated' });
    return account;
  }

  async function signOut() {
    const csrfToken = sessionState.account?.csrfToken;

    try {
      if (csrfToken) {
        await logoutSession(csrfToken);
      }
    } finally {
      setSessionState({ account: null, status: 'unauthenticated' });
    }
  }

  const value = {
    account: sessionState.account,
    status: sessionState.status,
    signIn,
    signOut,
  };

  return (
    <SessionContext.Provider value={value}>
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const session = useContext(SessionContext);

  if (session === null) {
    throw new Error('useSession must be used inside SessionProvider.');
  }

  return session;
}
