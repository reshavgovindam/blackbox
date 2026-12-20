import hmac
import os
from collections.abc import Awaitable, Callable

from fastapi import Request
from starlette.responses import JSONResponse, Response

from app.core.access_mode import legacy_local_enabled
from app.core.rate_limit import auth_limiter


async def require_api_token(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    token = os.getenv("BLACKBOX_API_TOKEN")
    path = request.url.path
    protected = path == "/api/v1" or path.startswith("/api/v1/")

    if protected:
        supplied = request.headers.get("Authorization", "")
        expected = f"Bearer {token}"
        if (token and not hmac.compare_digest(
            supplied.encode(), expected.encode()
        )) or (not token and not legacy_local_enabled()):
            return JSONResponse(
                status_code=401,
                content={"detail": "Unauthorized"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        if request.method == "POST" and path in {
            "/api/v1/auth/login",
            "/api/v1/auth/register",
        }:
            peer = request.client.host if request.client else "unknown"
            # Do not trust caller-supplied forwarding headers.
            if not auth_limiter.allow(f"auth:{peer}", 12):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many authentication requests"},
                    headers={"Retry-After": "60", "Cache-Control": "no-store"},
                )

    response = await call_next(request)
    if protected:
        response.headers["Cache-Control"] = "no-store"
    return response
