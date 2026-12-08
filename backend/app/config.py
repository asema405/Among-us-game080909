from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://shadow:shadow@localhost:5433/shadow_station"

    # Разрешённые origin'ы через запятую + regex для локальной сети (192.168.x.x, 10.x.x.x).
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cors_origin_regex: str = r"^http://(192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}):5173$"

    max_players: int = 10
    min_players: int = 3

    # Сколько секунд игрок может быть оффлайн в лобби, прежде чем его уберут из списка.
    disconnect_grace_seconds: float = 5.0
    # Сколько секунд дать новому игроку, чтобы открыть WebSocket после создания/входа.
    initial_connect_seconds: float = 15.0

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
