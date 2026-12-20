import hmac
import os
from collections.abc import Awaitable, Callable

from fastapi import Request
from starlette.responses import JSONResponse, Response


async def require_api_token(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    token = os.getenv("BLACKBOX_API_TOKEN")

    path = request.url.path

    protected = (
        path == "/api/v1"
        or path.startswith("/api/v1/")
    )

    if token and protected:
        supplied = request.headers.get(
            "Authorization", ""
        )

        expected = f"Bearer {token}"

        if not hmac.compare_digest(
            supplied.encode("utf-8"),
            expected.encode("utf-8"),
        ):
            return JSONResponse(
                status_code=401,
                content={"detail": "Unauthorized"},
                headers={"WWW-Authenticate": "Bearer"},
            )

    return await call_next(request)
