import Alert from '../components/Alert.jsx';
import PlayerList from '../components/PlayerList.jsx';

export default function GameScreen({ lobby, myId, connection, notice, onLeave }) {
  return (
    <main className="shell">
      <section className="card wide">
        <h1 className="title big">Игра началась</h1>
        <p className="muted">Лобби {lobby.code}. Все игроки перенесены на станцию. Игровая карта и движение появятся на следующем этапе.</p>
        {connection !== 'open' && <Alert kind="info">Связь потеряна. Переподключаемся…</Alert>}
        <Alert>{notice}</Alert>
        <div className="section-head">
          <h2 className="title">Игроки на станции</h2>
          <span className="counter">{lobby.players.length}</span>
        </div>
        <PlayerList players={lobby.players} myId={myId} />
        <div className="footer">
          <button className="btn btn-ghost" onClick={onLeave}>
            Покинуть игру
          </button>
        </div>
      </section>
    </main>
  );
}
