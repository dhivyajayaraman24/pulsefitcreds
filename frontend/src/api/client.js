const JSON_HEADERS = {
  Accept: 'application/json',
  'Content-Type': 'application/json',
};

async function readJson(response) {
  if (response.status === 204) {
    return null;
  }

  return response.json();
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    credentials: 'same-origin',
    ...options,
    headers: {
      Accept: 'application/json',
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = new Error('Request failed.');
    error.status = response.status;
    throw error;
  }

  return readJson(response);
}

export function getCurrentAccount() {
  return request('/api/v1/me');
}

export function getInitialLoginHint() {
  return request('/api/v1/auth/initial-login', {
    headers: {
      Accept: 'application/json',
    },
  });
}

export function loginWithPassword({ email, password }) {
  return request('/api/v1/auth/login', {
    method: 'POST',
    headers: JSON_HEADERS,
    body: JSON.stringify({ email, password }),
  });
}

export function logoutSession(csrfToken) {
  return request('/api/v1/auth/logout', {
    method: 'POST',
    headers: {
      ...JSON_HEADERS,
      'x-csrf-token': csrfToken,
    },
  });
}
