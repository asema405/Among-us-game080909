import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import engine, init_db
from app.lobby.errors import LobbyError
from app.routes import lobby as lobby_routes
from app.services import lobby_service
from app.websocket import lobby_ws

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("shadow_station")


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await init_db()
    except Exception:
        logger.error("Не удалось подключиться к PostgreSQL. Проверьте DATABASE_URL и что база запущена.")
        raise
    await lobby_service.recover_after_restart()
    yield
    await engine.dispose()


app = FastAPI(title="Shadow Station API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(LobbyError)
async def lobby_error_handler(_: Request, exc: LobbyError) -> JSONResponse:
    return _error(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, __: RequestValidationError) -> JSONResponse:
    return _error(422, "bad_request", "Некорректный запрос")


@app.exception_handler(SQLAlchemyError)
async def db_error_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.exception("Ошибка базы данных", exc_info=exc)
    return _error(503, "db_error", "Сервер временно недоступен (ошибка базы данных). Попробуйте позже.")


@app.exception_handler(OSError)
async def os_error_handler(_: Request, exc: OSError) -> JSONResponse:
    logger.exception("Ошибка соединения с базой данных", exc_info=exc)
    return _error(503, "db_unavailable", "Сервер временно недоступен. Попробуйте позже.")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


app.include_router(lobby_routes.router, prefix="/api")
app.include_router(lobby_ws.router)
