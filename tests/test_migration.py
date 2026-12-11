"""Import checks only. TODO: Verify transformations and repeat loads with fixtures."""

from importlib import import_module


def test_mongodb_and_api_imports(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected client or connection during import")

    monkeypatch.setattr("pymongo.MongoClient", forbidden)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    for module in (
        "app.mongodb.connection", "app.mongodb.collections", "app.mongodb.schemas",
        "app.migration.transformer", "app.migration.loader", "app.migration.migrate",
        "scripts.migrate_data", "scripts.verify_migration",
        "app.api.schemas", "app.api.services",
    ):
        import_module(module)
