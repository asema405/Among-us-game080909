import { Link } from 'react-router-dom';
import { loadSession } from '../services/session.js';

export default function MainMenu() {
  const session = loadSession();

  return (
    <main className="shell">
      <section className="card hero">
        <h1 className="logo">Shadow Station</h1>
        <p className="tagline">
          На станции дрейфует экипаж, и среди него есть предатель. Выполняйте задания, ищите улики, голосуйте — пока станция ещё цела.
        </p>
        <div className="stack">
          {session && (
            <Link className="btn btn-accent" to={`/lobby/${session.code}`}>
              Вернуться в лобби {session.code}
            </Link>
          )}
          <Link className="btn btn-primary" to="/create">
            Создать игру
          </Link>
          <Link className="btn btn-ghost" to="/join">
            Присоединиться по коду
          </Link>
        </div>
      </section>
    </main>
  );
}
