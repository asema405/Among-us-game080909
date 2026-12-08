import { useEffect, useMemo } from 'react';
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom';
import useRoomSocket from '../hooks/useRoomSocket.js';
import { clearSession, loadSession } from '../services/session.js';
import Lobby from '../lobby/Lobby.jsx';
import GameScreen from '../game/GameScreen.jsx';

export default function RoomPage() {
  const { code: rawCode } = useParams();
  const code = rawCode.toUpperCase();
  const navigate = useNavigate();

  const session = useMemo(() => {
    const saved = loadSession();
    return saved && saved.code === code ? saved : null;
  }, [code]);

  const { lobby, connection, fatal, notice, send } = useRoomSocket(session);

  useEffect(() => {
    if (fatal) clearSession();
  }, [fatal]);

  if (!session) return <Navigate to={`/join?code=${code}`} replace />;

  if (fatal) {
    return (
      <main className="shell">
        <section className="card center">
          <h2 className="title">Не удалось войти в лобби</h2>
          <p className="muted">{fatal}</p>
          <div className="stack">
            <Link className="btn btn-primary" to={`/join?code=${code}`}>
              Войти снова
            </Link>
            <Link className="btn btn-ghost" to="/">
              В главное меню
            </Link>
          </div>
        </section>
      </main>
    );
  }

  if (!lobby) {
    return (
      <main className="shell">
        <section className="card center">
          <div className="spinner" aria-hidden="true" />
          <p className="muted">{connection === 'reconnecting' ? 'Сервер не отвечает. Пробуем снова…' : 'Подключаемся к лобби…'}</p>
        </section>
      </main>
    );
  }

  const leave = () => {
    send({ type: 'leave' });
    clearSession();
    navigate('/');
  };

  if (lobby.status === 'playing') {
    return <GameScreen lobby={lobby} myId={session.playerId} connection={connection} notice={notice} onLeave={leave} />;
  }

  return (
    <Lobby
      lobby={lobby}
      myId={session.playerId}
      connection={connection}
      notice={notice}
      onStart={() => send({ type: 'start_game' })}
      onLeave={leave}
    />
  );
}
