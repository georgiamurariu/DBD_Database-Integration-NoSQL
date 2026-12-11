"""Lazy PostgreSQL access for read-only extraction."""

from contextlib import contextmanager
from functools import lru_cache
from typing import Iterator

from pydantic import ValidationError
from psycopg import Error as PsycopgError
from sqlalchemy import Connection, Engine, create_engine, make_url
from sqlalchemy.exc import SQLAlchemyError

from app.config.settings import Settings


class SourceError(RuntimeError):
    """A message safe to display without exposing the source URL."""


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Reuse the engine for this process. No connection is opened on import."""
    try:
        secret = Settings().sql_database_url
        if not secret or not secret.get_secret_value().strip():
            raise SourceError("Set SQL_DATABASE_URL in Project 2's .env or environment.")
        url = make_url(secret.get_secret_value())
        if url.drivername not in {"postgresql", "postgresql+psycopg"} or not url.database:
            raise ValueError
        return create_engine(
            url.set(drivername="postgresql+psycopg"),
            pool_pre_ping=True,
            isolation_level="REPEATABLE READ",
            connect_args={"connect_timeout": 5},
            hide_parameters=True,
        )
    except (ValidationError, ValueError, SQLAlchemyError, PsycopgError):
        raise SourceError("Check settings and SQL_DATABASE_URL (PostgreSQL database required).") from None


@contextmanager
def read_snapshot() -> Iterator[Connection]:
    """Share one consistent snapshot across tables and roll back on close."""
    try:
        with get_engine().connect() as conn:
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            if conn.exec_driver_sql("SHOW transaction_read_only").scalar_one() != "on":
                raise SourceError("PostgreSQL did not confirm read-only mode.")
            yield conn
    except (SQLAlchemyError, PsycopgError):
        raise SourceError(
            "Cannot read EyeTrackDB. Check PostgreSQL availability, credentials, "
            "processed schema and SELECT privileges."
        ) from None


def verify_connection() -> None:
    """Raise SourceError if a read-only PostgreSQL transaction cannot start."""
    with read_snapshot():
        pass
