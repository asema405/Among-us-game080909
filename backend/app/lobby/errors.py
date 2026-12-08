class LobbyError(Exception):
    """Ожидаемая ошибка с понятным пользователю сообщением."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
