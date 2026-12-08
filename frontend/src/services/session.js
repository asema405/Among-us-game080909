// Сессия хранится в sessionStorage: у каждой вкладки своя, поэтому можно
// тестировать нескольких игроков в одном браузере.
const KEY = 'shadow-station-session';

export function saveSession(session) {
  sessionStorage.setItem(KEY, JSON.stringify(session));
}

export function loadSession() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY));
  } catch {
    return null;
  }
}

export function clearSession() {
  sessionStorage.removeItem(KEY);
}
