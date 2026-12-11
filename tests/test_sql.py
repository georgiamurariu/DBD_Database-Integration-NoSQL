"""SQL import smoke test. TODO: Test keys, joins and failures after extraction exists."""

from importlib import import_module


def test_sql_imports(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected SQL engine or connection during import")

    monkeypatch.setattr("sqlalchemy.create_engine", forbidden)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    for module in ("app.sql.connection", "app.sql.models", "app.sql.extractor",
                   "scripts.extract_sql"):
        import_module(module)
