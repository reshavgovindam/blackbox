"""Resolve a direct PostgreSQL URL with verified TLS."""
import certifi
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def postgres_url(raw: str) -> URL:
    try:
        url = make_url(raw)
    except ArgumentError:
        raise ValueError("Invalid PostgreSQL connection configuration") from None
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("A PostgreSQL URL is required")
    if not url.host or not url.database or not url.username or not url.password:
        raise ValueError("Incomplete PostgreSQL connection configuration")
    if "-pooler" in url.host:
        raise ValueError("Use the direct Neon connection, not the pooled URL")
    return url.set(drivername="postgresql+psycopg").update_query_dict(
        {"sslmode": "verify-full", "sslrootcert": certifi.where()}
    )
