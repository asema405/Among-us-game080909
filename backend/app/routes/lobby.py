from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.lobby import CreateLobbyRequest, JoinLobbyRequest, JoinResponse, LobbyState
from app.services import lobby_service

router = APIRouter(prefix="/lobbies", tags=["lobbies"])


@router.post("", response_model=JoinResponse)
async def create_lobby(body: CreateLobbyRequest, db: AsyncSession = Depends(get_db)) -> JoinResponse:
    return await lobby_service.create_lobby(db, body.name)


@router.post("/join", response_model=JoinResponse)
async def join_lobby(body: JoinLobbyRequest, db: AsyncSession = Depends(get_db)) -> JoinResponse:
    return await lobby_service.join_lobby(db, body.name, body.code)


@router.get("/{code}", response_model=LobbyState)
async def get_lobby(code: str, db: AsyncSession = Depends(get_db)) -> LobbyState:
    return await lobby_service.get_lobby_state(db, code)
