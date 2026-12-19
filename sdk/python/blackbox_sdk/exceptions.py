class BlackBoxError(Exception):
    """Base exception for BlackBox SDK errors."""


class BlackBoxConnectionError(BlackBoxError):
    """Raised when the BlackBox API cannot be reached."""


class BlackBoxAPIError(BlackBoxError):
    """Raised when the BlackBox API rejects a request."""

    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(
            f"BlackBox API returned HTTP {status_code}"
        )
