import asyncio
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Хранит активные WebSocket-соединения по комнатам. Это единственный источник правды
    о том, кто сейчас онлайн (в БД такой флаг не хранится, чтобы не рассинхронизироваться)."""

    def __init__(self) -> None:
        self._rooms: dict[str, dict[int, WebSocket]] = {}
        self._removals: dict[int, asyncio.Task] = {}

    async def connect(self, code: str, player_id: int, ws: WebSocket) -> None:
        room = self._rooms.setdefault(code, {})
        old = room.get(player_id)
        room[player_id] = ws
        self.cancel_removal(player_id)
        if old is not None and old is not ws:
            try:
                await old.close(code=4409, reason="Открыто в другом окне")
            except Exception:  # соединение уже закрыто
                pass

    def disconnect(self, code: str, player_id: int, ws: WebSocket) -> bool:
        """Возвращает True, если это было актуальное соединение игрока."""
        room = self._rooms.get(code)
        if not room or room.get(player_id) is not ws:
            return False
        del room[player_id]
        if not room:
            del self._rooms[code]
        return True

    def is_online(self, code: str, player_id: int) -> bool:
        return player_id in self._rooms.get(code, {})

    def online_ids(self, code: str) -> set[int]:
        return set(self._rooms.get(code, {}).keys())

    async def broadcast(self, code: str, payload: dict) -> None:
        for ws in list(self._rooms.get(code, {}).values()):
            try:
                await ws.send_json(payload)
            except Exception:
                logger.debug("Не удалось отправить сообщение, соединение будет закрыто обработчиком")

    # --- отложенное удаление игроков (grace-период после отключения) ---

    def set_removal(self, player_id: int, task: asyncio.Task) -> None:
        self.cancel_removal(player_id)
        self._removals[player_id] = task

    def cancel_removal(self, player_id: int) -> None:
        task = self._removals.pop(player_id, None)
        if task is not None and not task.done():
            task.cancel()

    def pop_removal(self, player_id: int) -> None:
        if self._removals.get(player_id) is asyncio.current_task():
            del self._removals[player_id]


manager = ConnectionManager()
