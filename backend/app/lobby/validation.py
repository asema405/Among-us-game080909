import re

from app.lobby.errors import LobbyError

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # без похожих символов: 0/O, 1/I
CODE_LENGTH = 5
MAX_NAME_LENGTH = 16

_NAME_RE = re.compile(r"^[\w\- ]+$")


def validate_name(raw: str | None) -> str:
    name = " ".join((raw or "").split())
    if not name:
        raise LobbyError("name_empty", "Введите имя", 422)
    if len(name) > MAX_NAME_LENGTH:
        raise LobbyError("name_too_long", f"Имя не должно быть длиннее {MAX_NAME_LENGTH} символов", 422)
    if not _NAME_RE.match(name):
        raise LobbyError("name_invalid", "Имя может содержать буквы, цифры, пробел, «_» и «-»", 422)
    return name


def name_key(name: str) -> str:
    return name.casefold()


def validate_code(raw: str | None) -> str:
    code = (raw or "").strip().upper()
    if not code:
        raise LobbyError("code_empty", "Введите код лобби", 422)
    if len(code) != CODE_LENGTH or any(ch not in CODE_ALPHABET for ch in code):
        raise LobbyError("code_invalid", "Неверный код лобби. Код состоит из 5 символов, например A7K92", 422)
    return code
