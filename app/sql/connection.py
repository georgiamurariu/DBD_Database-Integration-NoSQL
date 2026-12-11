"""Georgiana | Read-only SQL access."""

# TODO: Build get_engine() lazily from Settings.sql_database_url using SQLAlchemy 2.
# Require a read-only role. Scope sessions to extraction, close on error and redact URLs.
