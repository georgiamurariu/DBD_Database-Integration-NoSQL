"""Lazy process-wide Atlas client. Close after the last consumer exits."""

from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database


class TargetError(RuntimeError):
    """Safe diagnostic for the CLI."""


@lru_cache(maxsize=1)
def get_database() -> Database:
    from app.config.settings import Settings

    client = None
    try:
        settings = Settings()
        uri = settings.mongodb_uri
        name = (settings.mongodb_database or "").strip()
        if not uri or not uri.get_secret_value().strip() or not name:
            raise TargetError("Set MONGODB_URI and MONGODB_DATABASE.")
        client = MongoClient(
            uri.get_secret_value().strip(), connect=False, tz_aware=True,
            serverSelectionTimeoutMS=8000, connectTimeoutMS=5000, socketTimeoutMS=60000,
        )
        database = client[name]
        if not database.write_concern.acknowledged:
            raise ValueError
        return database
    except TargetError:
        raise
    except Exception:
        if client is not None:
            client.close()
        raise TargetError("Check MONGODB_URI and MONGODB_DATABASE settings.") from None


def verify_connection() -> Database:
    database = get_database()
    try:
        database.command("ping")
    except Exception:
        raise TargetError("Atlas ping failed. Check credentials, DNS and IP access.") from None
    return database


def close_client() -> None:
    if get_database.cache_info().currsize:
        get_database().client.close()
        get_database.cache_clear()
