import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import Alert from '../components/Alert.jsx';
import { joinLobby } from '../services/api.js';
import { saveSession } from '../services/session.js';

const cleanCode = (value) => value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 5);

export default function JoinLobby() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [name, setName] = useState('');
  const [code, setCode] = useState(cleanCode(params.get('code') || ''));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    if (busy) return;
    if (!name.trim()) {
      setError('Введите имя');
      return;
    }
    if (!code) {
      setError('Введите код лобби');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const result = await joinLobby(name, code);
      saveSession({ code: result.lobby.code, playerId: result.player_id, token: result.token });
      navigate(`/lobby/${result.lobby.code}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <form className="card" onSubmit={onSubmit} noValidate>
        <h2 className="title">Вход в лобби</h2>
        <p className="muted">Попросите у хоста код из 5 символов.</p>
        <label className="field">
          <span>Ваше имя</span>
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={16} placeholder="Например, Асель" autoFocus={!code} />
        </label>
        <label className="field">
          <span>Код лобби</span>
          <input
            className="code-input"
            value={code}
            onChange={(e) => setCode(cleanCode(e.target.value))}
            placeholder="A7K92"
            autoComplete="off"
            autoFocus={Boolean(code)}
          />
        </label>
        <Alert>{error}</Alert>
        <div className="stack">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Подключаемся…' : 'Присоединиться'}
          </button>
          <Link className="btn btn-ghost" to="/">
            Назад
          </Link>
        </div>
      </form>
    </main>
  );
}
