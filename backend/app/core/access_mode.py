import os


def legacy_local_enabled() -> bool:
    """Explicit compatibility mode; never enabled in production."""
    return (
        os.getenv("BLACKBOX_LEGACY_LOCAL") == "1"
        and os.getenv("BLACKBOX_ENV", "development").lower() != "production"
    )
