const API_URL = (import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.hostname}:8000`).replace(/\/$/, '');

export const WS_URL = API_URL.replace(/^http/, 'ws');

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
  } catch {
    throw new ApiError('network', 'Сервер недоступен. Проверьте, что backend запущен.', 0);
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const error = data && data.error;
    throw new ApiError(
      (error && error.code) || 'unknown',
      (error && error.message) || 'Что-то пошло не так. Попробуйте ещё раз.',
      response.status,
    );
  }
  return data;
}

export function createLobby(name) {
  return request('/lobbies', { method: 'POST', body: JSON.stringify({ name }) });
}

export function joinLobby(name, code) {
  return request('/lobbies/join', { method: 'POST', body: JSON.stringify({ name, code }) });
}
