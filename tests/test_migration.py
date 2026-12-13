"""Offline tests for the SQL-to-BSON pipeline and CLI."""

import subprocess
import sys
from pathlib import Path
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pymongo.errors import BulkWriteError, ConnectionFailure

from app.migration import migrate
from app.migration.transformer import InvalidRecord, transform_records
from app.mongodb import collections, connection
from app.sql.models import TABLES
from scripts import migrate_data, verify_migration


def test_lazy_imports():
    # A fresh interpreter avoids false positives from modules cached by pytest.
    subprocess.run([sys.executable, "-c", """
from unittest.mock import patch
with patch("socket.socket.connect", side_effect=AssertionError), patch(
    "pymongo.MongoClient", side_effect=AssertionError
) as client:
    import scripts.migrate_data, scripts.verify_migration
    import app.mongodb.schemas, app.api.schemas, app.api.services
    client.assert_not_called()
"""], cwd=Path(__file__).resolve().parents[1], check=True)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("MONGODB_URI", "MONGODB_DATABASE", "SQL_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    yield
    connection.close_client()


def test_configuration(monkeypatch):
    with pytest.raises(connection.TargetError, match="MONGODB_URI"):
        connection.get_database()
    monkeypatch.setenv("MONGODB_URI", "mongodb+srv://user:private@example.com")
    with pytest.raises(connection.TargetError, match="MONGODB_DATABASE"):
        connection.get_database()
    monkeypatch.setenv("MONGODB_DATABASE", "demo")
    factory = MagicMock()
    monkeypatch.setattr(connection, "MongoClient", factory)
    factory.side_effect = ValueError("private")
    with pytest.raises(connection.TargetError) as error:
        connection.get_database()
    assert "private" not in str(error.value)
    factory.side_effect = None
    db = connection.verify_connection()
    assert connection.get_database() is db
    assert factory.call_count == 2
    db.command.assert_called_once_with("ping")
    db.command.side_effect = ConnectionFailure("private")
    with pytest.raises(connection.TargetError, match="ping"):
        connection.verify_connection()
    connection.close_client()
    db.client.close.assert_called_once()


def test_indexes():
    db = {"sessions": MagicMock(), "gaze_samples": MagicMock()}
    sessions, samples = collections.get_collections(db)
    collections.create_indexes(db)
    sessions.create_index.assert_called_once_with("session_id", unique=True, sparse=True)
    samples.create_index.assert_any_call("sample_id", unique=True, sparse=True)
    samples.create_index.assert_any_call("session_id")


@pytest.fixture
def rows():
    def batch(index, **fields):
        table = TABLES[index]
        return dict(table=table.fullname, primary_key=table.primary_key.columns.keys(),
                    foreign_keys={fk.parent.name: fk.target_fullname for fk in table.foreign_keys},
                    records=[dict.fromkeys(table.columns.keys()) | fields])

    return [
        batch(0, session_id=7, import_file_id=2,
              started_at=datetime(2026, 1, 1, 2, 0, 0, 123456, timezone(timedelta(hours=2)))),
        batch(1, session_id=7, sample_id=9, raw_id=3, system_timestamp=2**56 + 1),
        batch(1, session_id=7, sample_id=10, raw_id=4),
        batch(2, sample_id=9, eye="L", gaze_x=0.125, gaze_valid=False),
        batch(2, sample_id=9, eye="R", pupil_valid=True),
    ]


def test_cross_batch(rows):
    assert list(transform_records([])) == []
    (_, [session]), (_, [sample]), (_, [empty]) = transform_records(rows, 1)
    assert session["started_at"] == "2026-01-01T00:00:00.123456+00:00"
    assert session["ended_at"] is None
    assert sample["session_id"] == empty["session_id"] == session["_id"] == 7
    assert sample["system_timestamp"] == 2**56 + 1
    assert empty["eye_measurements"] == []
    eyes = sample["eye_measurements"]
    assert [(e["sample_id"], e["eye"]) for e in eyes] == [(9, "L"), (9, "R")]
    assert eyes[0]["gaze_valid"] is False and eyes[0]["gaze_x"] == 0.125
    assert eyes[1]["pupil_valid"] is True


@pytest.mark.parametrize("index,field,value", [
    (1, "session_id", 99), (3, "sample_id", 99), (4, "eye", "L"),
    (3, "eye", "X"), (0, "started_at", datetime(2026, 1, 1)),
    (1, "raw_id", 2**64), (1, "sample_id", None),
])
def test_bad_input_before_first_write(rows, index, field, value):
    rows[index]["records"][0][field] = value
    with pytest.raises(InvalidRecord):
        next(transform_records(rows))


class Collection:
    """Small in-memory implementation of the used PyMongo operations."""

    def __init__(self, name):
        self.name = name
        self.docs = {}
        self.create_index = MagicMock()

    def bulk_write(self, operations, ordered):
        assert ordered
        inserted = updated = 0
        for op in operations:
            identity = op._filter["_id"]
            fields = op._doc["$set"]
            assert op._upsert and "_id" not in fields
            if identity not in self.docs:
                inserted += 1
                self.docs[identity] = dict(op._filter)
            elif self.docs[identity]["source"] != op._filter["source"]:
                raise BulkWriteError({"writeErrors": [{"code": 11000, "errmsg": "private"}]})
            elif any(self.docs[identity][k] != v for k, v in fields.items()):
                updated += 1
            self.docs[identity].update(fields)
        return SimpleNamespace(upserted_count=inserted, modified_count=updated,
                               matched_count=len(operations) - inserted)

    def count_documents(self, query):
        return sum(query.items() <= doc.items() for doc in self.docs.values())

    def find(self, query):
        (key, condition), = query.items()
        return nullcontext([d for d in self.docs.values() if d.get(key) in condition["$in"]])


@pytest.fixture
def target(monkeypatch, rows):
    db = {name: Collection(name) for name in collections.KEYS}
    monkeypatch.setattr(migrate.sql, "get_engine", MagicMock())
    monkeypatch.setattr(migrate.sql, "verify_connection", MagicMock())
    monkeypatch.setattr(migrate, "extract_records", lambda batch_size: (r for r in rows))
    monkeypatch.setattr(connection, "verify_connection", MagicMock(return_value=db))
    return db


def test_dry_run(target, capsys):
    assert migrate_data.main(["--dry-run", "--batch-size", "1"]) == 0
    connection.verify_connection.assert_not_called()
    assert "processed.eye_measurements=2" in capsys.readouterr().out
    migrate.sql.get_engine().dispose.assert_called_once()


def test_retry_and_audit(target, rows, capsys):
    samples = target["gaze_samples"].docs
    samples[10] = {"_id": 10, "source": "api"}
    assert migrate_data.main(["--batch-size", "1"]) == 1
    assert "private" not in capsys.readouterr().err
    assert samples.pop(10)["source"] == "api"
    assert migrate.run_migration()["Loaded"]["inserted"] == 1
    samples[9]["note"] = "keep"
    samples["api"] = {"_id": "api"}
    assert migrate.run_migration()["Loaded"] == dict(inserted=0, updated=0, skipped=3)
    assert len(samples) == 3 and samples[9]["note"] == "keep"
    rows.pop()
    assert migrate.run_migration()["Loaded"]["updated"] == 1
    assert len(samples[9]["eye_measurements"]) == 1
    assert verify_migration.main([]) == 0
    samples[9]["eye_measurements"].clear()
    samples[10]["session_id"] = 42
    samples["duplicate"] = dict(samples[9], _id="duplicate")
    target["sessions"].docs.clear()
    assert verify_migration.main([]) == 1
    report = capsys.readouterr().out
    for issue in ("duplicate=1", "missing=1", "gaze_samples.eye_measurements=2",
                  "gaze_samples.session_id=1"):
        assert issue in report


def test_extractor_to_cli(monkeypatch, capsys):
    from sqlalchemy import create_engine
    from app.sql import extractor

    engine = create_engine("sqlite://")
    monkeypatch.setattr(migrate.sql, "get_engine", MagicMock())
    monkeypatch.setattr(migrate.sql, "verify_connection", MagicMock())
    with engine.connect() as conn:
        conn.exec_driver_sql("ATTACH DATABASE ':memory:' AS processed")
        for table in TABLES:
            table.create(conn)
        sessions, samples, eyes = TABLES
        conn.execute(sessions.insert(), dict(session_id=1, import_file_id=5))
        conn.execute(samples.insert(), dict(session_id=1, sample_id=2, raw_id=6))
        conn.execute(eyes.insert(), [dict(sample_id=2, eye=side) for side in "LR"])
        monkeypatch.setattr(extractor, "read_snapshot", lambda: nullcontext(conn))
        assert migrate_data.main(["--dry-run", "--batch-size", "1"]) == 0
    engine.dispose()
    report = capsys.readouterr().out
    assert "processed.eye_measurements=2" in report
    assert "Transformed sessions=1 gaze_samples=1" in report
