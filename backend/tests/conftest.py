import os
from uuid import uuid4

import httpx
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

import app.models
from app.db.postgres import postgres_url
from app.db.session import Base, get_db
from app.main import app


@pytest_asyncio.fixture
async def session_factory(tmp_path):
    pg_test_url = os.getenv("BLACKBOX_TEST_POSTGRES_URL")
    if pg_test_url:
        # A new randomly named schema per test; never clear the public schema.
        schema = "bbtest_" + uuid4().hex
        url = postgres_url(pg_test_url)
        admin = create_async_engine(url, pool_pre_ping=True)
        try:
            async with admin.begin() as connection:
                await connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            engine = create_async_engine(
                url,
                connect_args={"options": f"-c search_path={schema}"},
                isolation_level="READ COMMITTED",
                pool_size=3,
                max_overflow=2,
            )
            try:
                async with engine.begin() as connection:
                    await connection.run_sync(Base.metadata.create_all)
                yield async_sessionmaker(engine, expire_on_commit=False)
            finally:
                await engine.dispose()
                async with admin.begin() as connection:
                    await connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        finally:
            await admin.dispose()
        return

    database_path = tmp_path / "test_blackbox.db"

    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}"
    )

    async with engine.begin() as connection:
        await connection.run_sync(
            Base.metadata.create_all
        )

    factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    try:
        yield factory
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(session_factory):
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def api_client(session_factory, monkeypatch):
    # Original SDK and API tests exercise the explicit local compatibility mode.
    monkeypatch.setenv("BLACKBOX_LEGACY_LOCAL", "1")
    monkeypatch.setenv("BLACKBOX_ENV", "development")
    monkeypatch.delenv("BLACKBOX_API_TOKEN", raising=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        transport = httpx.ASGITransport(app=app)

        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            yield client

    finally:
        app.dependency_overrides.pop(get_db, None)
