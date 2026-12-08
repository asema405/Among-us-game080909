import json
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.lobby.errors import LobbyError
from app.lobby.manager import manager
from app.services import lobby_service

logger = logging.getLogger(__name__)
router = APIRouter()

DB_ERROR = "Ошибка базы данных. Попробуйте ещё раз."


async def _send_error(ws: WebSocket, code: str, message: str) -> None:
    await ws.send_json({"type": "error", "code": code, "message": message})


async def _dispatch(ws: WebSocket, code: str, player_id: int, raw: str) -> bool:
    """Обрабатывает одно сообщение клиента. Возвращает True, если соединение нужно закрыть."""
    try:
        message = json.loads(raw)
    except ValueError:
        message = None
    if not isinstance(message, dict):
        await _send_error(ws, "bad_message", "Некорректное сообщение")
        return False

    kind = message.get("type")
    try:
        if kind == "ping":
            await ws.send_json({"type": "pong"})
        elif kind == "start_game":
            await lobby_service.start_game(code, player_id)
        elif kind == "leave":
            manager.disconnect(code, player_id, ws)
            await lobby_service.leave_lobby(code, player_id)
            return True
        else:
            await _send_error(ws, "unknown_type", "Неизвестная команда")
    except LobbyError as exc:
        await _send_error(ws, exc.code, exc.message)
    except SQLAlchemyError:
        logger.exception("Ошибка БД при обработке сообщения")
        await _send_error(ws, "db_error", DB_ERROR)
    return False


@router.websocket("/ws/{code}")
async def lobby_socket(websocket: WebSocket, code: str, token: str = Query(default="")) -> None:
    code = code.strip().upper()
    await websocket.accept()

    try:
        async with SessionLocal() as db:
            player = await lobby_service.authenticate(db, code, token)
    except (SQLAlchemyError, OSError):
        logger.exception("Ошибка БД при подключении WebSocket")
        await websocket.close(code=1011, reason="Ошибка базы данных")
        return

    if player is None:
        await websocket.close(code=4401, reason="Сессия недействительна. Войдите в лобби заново.")
        return

    player_id = player.id
    await manager.connect(code, player_id, websocket)
    try:
        await lobby_service.on_connect(code, player_id)
        while True:
            raw = await websocket.receive_text()
            if await _dispatch(websocket, code, player_id, raw):
                await websocket.close(code=1000)
                break
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("Неожиданная ошибка WebSocket")
    finally:
        if manager.disconnect(code, player_id, websocket):
            try:
                await lobby_service.on_disconnect(code, player_id)
            except Exception:
                logger.exception("Ошибка при обработке отключения")
