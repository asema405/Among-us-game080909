from pydantic import BaseModel


class CreateLobbyRequest(BaseModel):
    name: str = ""


class JoinLobbyRequest(BaseModel):
    name: str = ""
    code: str = ""


class PlayerPublic(BaseModel):
    id: int
    name: str
    is_host: bool
    is_connected: bool


class LobbyState(BaseModel):
    code: str
    status: str
    min_players: int
    max_players: int
    players: list[PlayerPublic]


class JoinResponse(BaseModel):
    player_id: int
    token: str
    lobby: LobbyState
