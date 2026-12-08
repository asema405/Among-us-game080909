from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Lobby(Base):
    __tablename__ = "lobbies"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(5), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(16), default="lobby", server_default="lobby")
    max_players: Mapped[int] = mapped_column(Integer)
    min_players: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (UniqueConstraint("lobby_id", "name_key", name="uq_players_lobby_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lobby_id: Mapped[int] = mapped_column(ForeignKey("lobbies.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(16))
    # casefold() имени — для проверки уникальности без учёта регистра
    name_key: Mapped[str] = mapped_column(String(48))
    # секретный токен игрока: по нему сервер понимает, кто подключился по WebSocket
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    is_host: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
