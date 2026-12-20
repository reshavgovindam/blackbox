from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.agents import router as agents_router
from app.api.events import router as events_router
from app.api.executions import router as executions_router
from app.api.identity import router as identity_router
from app.api.integrity import router as integrity_router
from app.core.auth import require_api_token
from app.core.config import settings
from app.db.session import engine, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description=(
        "Tamper-evident AI execution recording infrastructure."
    ),
    version=settings.app_version,
    lifespan=lifespan,
)

app.middleware("http")(require_api_token)

app.include_router(events_router)
app.include_router(executions_router)


@app.get("/")
async def root():
    return {
        "project": settings.app_name,
        "tagline": "Every action leaves evidence.",
        "version": settings.app_version,
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "blackbox-api",
    }


app.include_router(integrity_router)

app.include_router(agents_router)

app.include_router(identity_router)
