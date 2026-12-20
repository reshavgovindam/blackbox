import pytest

from app.db.postgres import postgres_url


def test_postgres_uses_verified_tls():
    url = postgres_url("postgresql://user:example@db.example.test/demo?sslmode=require")
    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "verify-full"
    assert url.query["sslrootcert"]


@pytest.mark.parametrize("raw", [
    "sqlite+aiosqlite:///local.db",
    "postgresql://user:example@db-pooler.example.test/demo",
    "postgresql://db.example.test/demo",
])
def test_invalid_hosted_database_url_rejected(raw):
    with pytest.raises(ValueError):
        postgres_url(raw)
