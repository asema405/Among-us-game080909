import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.crud import lobby as crud
from app.database import SessionLocal
from app.lobby.errors import LobbyError
from app.lobby.manager import manager
from app.lobby.validation import name_key, validate_code, validate_name
from app.models import Lobby, Player
from app.schemas.lobby import JoinResponse, LobbyState, PlayerPublic

logger = logging.getLogger(__name__)

NOT_FOUND = ("lobby_not_found", "Лобби с таким кодом не найдено", 404)


async def _build_state(db: AsyncSession, lobby: Lobby) -> LobbyState:
    players = await crud.list_players(db, lobby.id)
    return LobbyState(
        code=lobby.code,
        status=lobby.status,
        min_players=lobby.min_players,
        max_players=lobby.max_players,
        players=[
            PlayerPublic(id=p.id, name=p.name, is_host=p.is_host, is_connected=manager.is_online(lobby.code, p.id))
            for p in players
        ],
    )


async def broadcast_state(code: str) -> None:
    async with SessionLocal() as db:
        lobby = await crud.get_lobby_by_code(db, code)
        if lobby is None:
            return
        state = await _build_state(db, lobby)
    await manager.broadcast(code, {"type": "lobby_state", "lobby": state.model_dump()})


# ---------- HTTP-сценарии ----------

async def create_lobby(db: AsyncSession, raw_name: str) -> JoinResponse:
    name = validate_name(raw_name)
    lobby, player = await crud.create_lobby(db, name, name_key(name), settings.max_players, settings.min_players)
    await db.commit()
    _schedule_removal(lobby.code, player.id, settings.initial_connect_seconds)
    return JoinResponse(player_id=player.id, token=player.token, lobby=await _build_state(db, lobby))


async def join_lobby(db: AsyncSession, raw_name: str, raw_code: str) -> JoinResponse:
    name = validate_name(raw_name)
    code = validate_code(raw_code)

    lobby = await crud.get_lobby_by_code(db, code, lock=True)
    if lobby is None:
        raise LobbyError(*NOT_FOUND)
    if lobby.status != "lobby":
        raise LobbyError("game_started", "Игра в этом лобби уже началась", 409)

    players = await crud.list_players(db, lobby.id)
    if len(players) >= lobby.max_players:
        raise LobbyError("lobby_full", f"Лобби заполнено (максимум {lobby.max_players} игроков)", 409)
    key = name_key(name)
    if any(p.name_key == key for p in players):
        raise LobbyError("name_taken", "Это имя уже занято в лобби. Выберите другое.", 409)

    player = await crud.add_player(db, lobby.id, name, key)
    await db.commit()
    _schedule_removal(lobby.code, player.id, settings.initial_connect_seconds)
    return JoinResponse(player_id=player.id, token=player.token, lobby=await _build_state(db, lobby))


async def get_lobby_state(db: AsyncSession, raw_code: str) -> LobbyState:
    code = validate_code(raw_code)
    lobby = await crud.get_lobby_by_code(db, code)
    if lobby is None:
        raise LobbyError(*NOT_FOUND)
    return await _build_state(db, lobby)


# ---------- WebSocket-сценарии ----------

async def authenticate(db: AsyncSession, code: str, token: str) -> Player | None:
    if not token:
        return None
    lobby = await crud.get_lobby_by_code(db, code)
    if lobby is None:
        return None
    player = await crud.get_player_by_token(db, token)
    if player is None or player.lobby_id != lobby.id:
        return None
    return player


async def on_connect(code: str, player_id: int) -> None:
    manager.cancel_removal(player_id)
    await broadcast_state(code)


async def on_disconnect(code: str, player_id: int) -> None:
    async with SessionLocal() as db:
        lobby = await crud.get_lobby_by_code(db, code)
        status = lobby.status if lobby else None
    await broadcast_state(code)
    if status == "lobby":
        _schedule_removal(code, player_id, settings.disconnect_grace_seconds)


async def leave_lobby(code: str, player_id: int) -> None:
    await _remove_from_lobby(code, player_id)


async def start_game(code: str, player_id: int) -> None:
    async with SessionLocal() as db:
        lobby = await crud.get_lobby_by_code(db, code, lock=True)
        if lobby is None:
            raise LobbyError(*NOT_FOUND)
        player = await db.get(Player, player_id)
        if player is None or player.lobby_id != lobby.id or not player.is_host:
            raise LobbyError("not_host", "Начать игру может только хост", 403)
        if lobby.status != "lobby":
            raise LobbyError("already_started", "Игра уже началась", 409)

        online = manager.online_ids(code)
        players = await crud.list_players(db, lobby.id)
        online_count = sum(1 for p in players if p.id in online)
        if online_count < lobby.min_players:
            raise LobbyError(
                "not_enough_players",
                f"Для старта нужно минимум {lobby.min_players} игрока онлайн (сейчас {online_count})",
                409,
            )

        await crud.remove_offline_players(db, lobby.id, online)
        lobby.status = "playing"
        await crud.create_game_session(db, lobby.id)
        await db.commit()

    await broadcast_state(code)


# ---------- внутренности ----------

async def _remove_from_lobby(code: str, player_id: int) -> None:
    async with SessionLocal() as db:
        player = await db.get(Player, player_id)
        if player is None:
            return
        lobby = await db.get(Lobby, player.lobby_id)
        # из уже начавшейся игры игрока не удаляем: это зона следующих этапов
        if lobby is not None and lobby.status == "lobby":
            await crud.remove_player(db, player, manager.online_ids(code))
            await db.commit()
    await broadcast_state(code)


def _schedule_removal(code: str, player_id: int, delay: float) -> None:
    async def job() -> None:
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            return
        manager.pop_removal(player_id)
        if manager.is_online(code, player_id):
            return
        try:
            await _remove_from_lobby(code, player_id)
        except Exception:
            logger.exception("Не удалось удалить отключившегося игрока %s", player_id)

    manager.set_removal(player_id, asyncio.create_task(job()))


async def recover_after_restart() -> None:
    """После перезапуска сервера никто не онлайн: игроков лобби удаляем, если они не вернутся."""
    async with SessionLocal() as db:
        rows = (
            await db.execute(
                select(Player.id, Lobby.code).join(Lobby, Lobby.id == Player.lobby_id).where(Lobby.status == "lobby")
            )
        ).all()
    for player_id, code in rows:
        _schedule_removal(code, player_id, settings.initial_connect_seconds)
