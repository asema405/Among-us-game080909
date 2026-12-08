import { useCallback, useEffect, useRef, useState } from 'react';
import { WS_URL } from '../services/api.js';

const PING_INTERVAL_MS = 25000;

export default function useRoomSocket(session) {
  const [lobby, setLobby] = useState(null);
  const [connection, setConnection] = useState('connecting'); // connecting | open | reconnecting
  const [fatal, setFatal] = useState(null);
  const [notice, setNotice] = useState(null);
  const wsRef = useRef(null);
  const noticeTimer = useRef(null);

  const code = session ? session.code : null;
  const token = session ? session.token : null;

  const showNotice = useCallback((text) => {
    setNotice(text);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 4500);
  }, []);

  useEffect(() => {
    if (!code || !token) return undefined;

    let disposed = false;
    let attempt = 0;
    let retryTimer = null;
    let pingTimer = null;

    const connect = () => {
      setConnection(attempt === 0 ? 'connecting' : 'reconnecting');
      const ws = new WebSocket(`${WS_URL}/ws/${encodeURIComponent(code)}?token=${encodeURIComponent(token)}`);
      wsRef.current = ws;

      ws.onopen = () => {
        attempt = 0;
        setConnection('open');
        pingTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: 'ping' }));
        }, PING_INTERVAL_MS);
      };

      ws.onmessage = (event) => {
        let message;
        try {
          message = JSON.parse(event.data);
        } catch {
          return;
        }
        if (message.type === 'lobby_state') setLobby(message.lobby);
        else if (message.type === 'error') showNotice(message.message);
      };

      ws.onclose = (event) => {
        clearInterval(pingTimer);
        if (disposed) return;
        // 44xx — сервер явно отклонил сессию, переподключаться бессмысленно
        if (event.code >= 4400 && event.code <= 4499) {
          setFatal(event.reason || 'Соединение с лобби потеряно. Войдите заново.');
          return;
        }
        setConnection('reconnecting');
        attempt += 1;
        retryTimer = setTimeout(connect, Math.min(1000 * attempt, 5000));
      };
    };

    connect();

    return () => {
      disposed = true;
      clearTimeout(retryTimer);
      clearInterval(pingTimer);
      const ws = wsRef.current;
      wsRef.current = null;
      if (ws) ws.close();
    };
  }, [code, token, showNotice]);

  useEffect(() => () => clearTimeout(noticeTimer.current), []);

  const send = useCallback(
    (message) => {
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(message));
        return true;
      }
      showNotice('Нет соединения с сервером. Подождите, идёт переподключение…');
      return false;
    },
    [showNotice],
  );

  return { lobby, connection, fatal, notice, send };
}
