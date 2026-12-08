const COLORS = ['#5eead4', '#fbbf24', '#f87171', '#a78bfa', '#60a5fa', '#f472b6', '#a3e635', '#fb923c', '#38bdf8', '#e879f9'];

export default function PlayerList({ players, myId }) {
  return (
    <ul className="players">
      {players.map((player) => (
        <li key={player.id} className={`player${player.is_connected ? '' : ' offline'}`}>
          <span className="avatar" style={{ '--c': COLORS[player.id % COLORS.length] }}>
            {player.name.slice(0, 1).toUpperCase()}
            <i className="dot" />
          </span>
          <span className="pname">
            {player.name}
            {player.id === myId && <em className="you">вы</em>}
          </span>
          {player.is_host && <span className="badge host">Хост</span>}
          {!player.is_connected && <span className="badge off">нет связи</span>}
        </li>
      ))}
    </ul>
  );
}
