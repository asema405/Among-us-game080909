import secrets

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.lobby.errors import LobbyError
from app.lobby.validation import CODE_ALPHABET, CODE_LENGTH
from app.models import GameSession, Lobby, Player


def _generate_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def _generate_token() -> str:
    return secrets.token_urlsafe(32)


async def get_lobby_by_code(db: AsyncSession, code: str, *, lock: bool = False) -> Lobby | None:
    stmt = select(Lobby).where(Lobby.code == code).execution_options(populate_existing=True)
    if lock:
        stmt = stmt.with_for_update()
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_player_by_token(db: AsyncSession, token: str) -> Player | None:
    stmt = select(Player).where(Player.token == token)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_players(db: AsyncSession, lobby_id: int) -> list[Player]:
    stmt = (
        select(Player)
        .where(Player.lobby_id == lobby_id)
        .order_by(Player.id)
        .execution_options(populate_existing=True)
    )
    return list((await db.execute(stmt)).scalars().all())


async def create_lobby(db: AsyncSession, name: str, key: str, max_players: int, min_players: int) -> tuple[Lobby, Player]:
    lobby: Lobby | None = None
    for _ in range(20):
        candidate = Lobby(code=_generate_code(), max_players=max_players, min_players=min_players)
        try:
            async with db.begin_nested():
                db.add(candidate)
                await db.flush()
            lobby = candidate
            break
        except IntegrityError:
            continue
    if lobby is None:
        raise LobbyError("code_generation_failed", "Не удалось создать уникальный код. Попробуйте ещё раз.", 503)

    player = Player(lobby_id=lobby.id, name=name, name_key=key, token=_generate_token(), is_host=True)
    db.add(player)
    await db.flush()
    return lobby, player


async def add_player(db: AsyncSession, lobby_id: int, name: str, key: str) -> Player:
    player = Player(lobby_id=lobby_id, name=name, name_key=key, token=_generate_token(), is_host=False)
    try:
        async with db.begin_nested():
            db.add(player)
            await db.flush()
    except IntegrityError:
        raise LobbyError("name_taken", "Это имя уже занято в лобби. Выберите другое.", 409)
    return player


async def remove_player(db: AsyncSession, player: Player, online_ids: set[int]) -> None:
    """Удаляет игрока. Если он был хостом — хостом становится другой игрок
    (предпочтительно тот, кто сейчас онлайн). Если игроков не осталось — удаляет лобби."""
    lobby_id = player.lobby_id
    # блокируем строку лобби, чтобы параллельные join/leave не конфликтовали
    await db.execute(select(Lobby.id).where(Lobby.id == lobby_id).with_for_update())
    await db.execute(delete(Player).where(Player.id == player.id))

    remaining = await list_players(db, lobby_id)
    if not remaining:
        await db.execute(delete(Lobby).where(Lobby.id == lobby_id))
        return
    if not any(p.is_host for p in remaining):
        new_host = next((p for p in remaining if p.id in online_ids), remaining[0])
        new_host.is_host = True


async def remove_offline_players(db: AsyncSession, lobby_id: int, online_ids: set[int]) -> None:
    stmt = delete(Player).where(Player.lobby_id == lobby_id)
    if online_ids:
        stmt = stmt.where(Player.id.not_in(online_ids))
    await db.execute(stmt)


async def create_game_session(db: AsyncSession, lobby_id: int) -> GameSession:
    session = GameSession(lobby_id=lobby_id, status="active")
    db.add(session)
    await db.flush()
    return session
