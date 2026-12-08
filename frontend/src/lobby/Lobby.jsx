import { useState } from 'react';
import Alert from '../components/Alert.jsx';
import PlayerList from '../components/PlayerList.jsx';

function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
  // запасной вариант для http:// в локальной сети, где Clipboard API недоступен
  return new Promise((resolve, reject) => {
    const area = document.createElement('textarea');
    area.value = text;
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    try {
      if (document.execCommand('copy')) resolve();
      else reject(new Error('copy failed'));
    } catch (err) {
      reject(err);
    } finally {
      document.body.removeChild(area);
    }
  });
}

export default function Lobby({ lobby, myId, connection, notice, onStart, onLeave }) {
  const [copied, setCopied] = useState('');

  const me = lobby.players.find((p) => p.id === myId);
  const isHost = Boolean(me && me.is_host);
  const online = lobby.players.filter((p) => p.is_connected).length;
  const canStart = isHost && online >= lobby.min_players && connection === 'open';

  async function copy(kind, text) {
    try {
      await copyText(text);
      setCopied(kind);
      setTimeout(() => setCopied(''), 1600);
    } catch {
      setCopied('');
    }
  }

  return (
    <main className="shell">
      <section className="card wide">
        <div className="room-head">
          <div>
            <p className="muted">Код лобби</p>
            <div className="room-code" aria-label={`Код лобби ${lobby.code}`}>
              {lobby.code}
            </div>
          </div>
          <div className="stack-row">
            <button className="btn btn-ghost btn-sm" onClick={() => copy('code', lobby.code)}>
              {copied === 'code' ? 'Скопировано' : 'Копировать код'}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={() => copy('link', `${window.location.origin}/join?code=${lobby.code}`)}>
              {copied === 'link' ? 'Скопировано' : 'Копировать ссылку'}
            </button>
          </div>
        </div>

        {connection !== 'open' && (
          <Alert kind="info">{connection === 'reconnecting' ? 'Связь потеряна. Переподключаемся…' : 'Подключаемся…'}</Alert>
        )}
        <Alert>{notice}</Alert>

        <div className="section-head">
          <h2 className="title">Экипаж</h2>
          <span className="counter">
            {lobby.players.length} / {lobby.max_players}
          </span>
        </div>
        <PlayerList players={lobby.players} myId={myId} />

        <div className="footer">
          {isHost ? (
            <>
              <button className="btn btn-primary" disabled={!canStart} onClick={onStart}>
                Начать игру
              </button>
              {online < lobby.min_players && (
                <p className="hint">
                  Для старта нужно минимум {lobby.min_players} игрока онлайн (сейчас {online})
                </p>
              )}
            </>
          ) : (
            <p className="hint">Ждём, пока хост начнёт игру…</p>
          )}
          <button className="btn btn-ghost" onClick={onLeave}>
            Выйти из лобби
          </button>
        </div>
      </section>
    </main>
  );
}
