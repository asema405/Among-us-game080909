import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Alert from '../components/Alert.jsx';
import { createLobby } from '../services/api.js';
import { saveSession } from '../services/session.js';

export default function CreateLobby() {
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    if (busy) return;
    if (!name.trim()) {
      setError('Введите имя');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const result = await createLobby(name);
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
        <h2 className="title">Новая игра</h2>
        <p className="muted">Вы станете хостом и получите код, который нужно передать друзьям.</p>
        <label className="field">
          <span>Ваше имя</span>
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={16} placeholder="Например, Айбек" autoFocus />
        </label>
        <Alert>{error}</Alert>
        <div className="stack">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Создаём…' : 'Создать лобби'}
          </button>
          <Link className="btn btn-ghost" to="/">
            Назад
          </Link>
        </div>
      </form>
    </main>
  );
}
