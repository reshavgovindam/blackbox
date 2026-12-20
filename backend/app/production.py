"""Single-worker hosted demo entrypoint with fail-closed startup."""
import asyncio
import os
from pathlib import Path

import uvicorn


def validate_environment() -> None:
    if os.getenv("BLACKBOX_ENV") != "production":
        raise RuntimeError("BLACKBOX_ENV must be production")
    if len(os.getenv("BLACKBOX_API_TOKEN", "")) < 43:
        raise RuntimeError("Configure a random service credential")
    if os.getenv("BLACKBOX_LEGACY_LOCAL") == "1":
        raise RuntimeError("Legacy access is forbidden")
    if os.getenv("BLACKBOX_ALLOW_REGISTRATION") == "1":
        raise RuntimeError("Public registration must remain disabled")
    if os.getenv("BLACKBOX_DATABASE_URL") != "sqlite+aiosqlite:////data/blackbox.db":
        raise RuntimeError("Configure the persistent SQLite database URL")
    if os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != "/data" or not Path("/data").is_dir():
        raise RuntimeError("Mount a Railway volume at /data")
    if os.getenv("BLACKBOX_MODEL_PROVIDER") != "groq" or not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("Configure hosted inference before starting")


async def bootstrap() -> None:
    from sqlalchemy import select

    from app.api.identity import Registration
    from app.core.security import hash_password
    from app.db.session import SessionLocal, engine, init_db
    from app.main import app  # noqa: F401 - register all models before create_all
    from app.models.identity import UserAccount, Workspace, WorkspaceMember

    try:
        await init_db()
        email = os.getenv("BLACKBOX_BOOTSTRAP_EMAIL")
        password = os.getenv("BLACKBOX_BOOTSTRAP_PASSWORD")
        if bool(email) != bool(password):
            raise RuntimeError("Supply both bootstrap values or remove both")
        async with SessionLocal() as db:
            existing = await db.scalar(select(UserAccount.user_id).limit(1))
            if existing:
                return  # Never replace an existing identity or reset its password.
            if not email or not password:
                raise RuntimeError("Empty database: configure one-time bootstrap credentials")
            try:
                data = Registration(email=email, password=password, workspace_name="BlackBox Demo")
            except ValueError:
                raise RuntimeError("Invalid bootstrap credentials") from None
            user = UserAccount(email=str(data.email).casefold(), password_hash=hash_password(password))
            workspace = Workspace(name=data.workspace_name)
            db.add_all([user, workspace])
            await db.flush()
            db.add(WorkspaceMember(user_id=user.user_id, workspace_id=workspace.workspace_id, role="admin"))
            await db.commit()
            print("Initial demo administrator created. Remove bootstrap variables now.", flush=True)
    finally:
        await engine.dispose()


def main() -> None:
    validate_environment()
    asyncio.run(bootstrap())
    os.environ.pop("BLACKBOX_BOOTSTRAP_EMAIL", None)
    os.environ.pop("BLACKBOX_BOOTSTRAP_PASSWORD", None)
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")),
                workers=1, proxy_headers=False)


if __name__ == "__main__":
    main()
