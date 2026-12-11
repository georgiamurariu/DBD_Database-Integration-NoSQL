"""Isolated configuration, transaction, row streaming and CLI checks."""

import json
import sys
from contextlib import nullcontext
from datetime import datetime, timezone
from unittest.mock import MagicMock, call

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app.sql import connection, extractor
from app.sql.models import TABLES, eye_measurements, gaze_samples, sessions
from scripts import extract_sql


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    clear_cache = connection.get_engine.cache_clear
    for key in ("SQL_DATABASE_URL", "sql_database_url"):
        monkeypatch.delenv(key, raising=False)
    clear_cache()
    yield
    clear_cache()


def test_config_and_reuse(monkeypatch):
    monkeypatch.setenv("SQL_DATABASE_URL", "postgresql://reader:private@localhost/eyetrackdb")
    engine = connection.get_engine()
    assert engine is connection.get_engine()
    assert engine.dialect.driver == "psycopg"
    assert "private" not in repr(engine)
    engine.dispose()


@pytest.mark.parametrize("url", ["", "private", "mysql://reader:private@localhost/db"])
def test_invalid_config(monkeypatch, url):
    monkeypatch.setenv("SQL_DATABASE_URL", url)
    with pytest.raises(connection.SourceError, match="SQL_DATABASE_URL") as error:
        connection.get_engine()
    assert "private" not in str(error.value)


def test_read_only_and_close(monkeypatch):
    engine = MagicMock()
    monkeypatch.setattr(connection, "get_engine", lambda: engine)
    scope = engine.connect.return_value
    conn = scope.__enter__.return_value
    conn.exec_driver_sql.return_value.scalar_one.return_value = "on"
    connection.verify_connection()
    assert conn.exec_driver_sql.call_args_list == [
        call("SET TRANSACTION READ ONLY"), call("SHOW transaction_read_only")
    ]
    scope.__exit__.assert_called_once()
    conn.exec_driver_sql.return_value.scalar_one.return_value = "off"
    with pytest.raises(connection.SourceError, match="read-only"):
        connection.verify_connection()


def test_cli_connection_failure(monkeypatch, capsys):
    engine = MagicMock()
    engine.connect.side_effect = OperationalError("private", {}, Exception("private"))
    monkeypatch.setattr(connection, "get_engine", lambda: engine)
    monkeypatch.setattr(sys, "argv", ["extract_sql"])
    assert extract_sql.main() == 1
    output = capsys.readouterr()
    assert "EyeTrackDB" in output.err and "private" not in output.err
    assert not output.out


@pytest.fixture
def rows(monkeypatch):
    # SQLite only exercises SELECTs on disposable tables, never production access.
    engine = create_engine("sqlite://")
    with engine.connect() as conn:
        conn.exec_driver_sql("ATTACH DATABASE ':memory:' AS processed")
        for table in TABLES:
            table.create(conn)
        monkeypatch.setattr(extractor, "read_snapshot", lambda: nullcontext(conn))
        yield conn
    engine.dispose()


def test_empty_and_invalid_batch(rows):
    assert list(extractor.extract_records()) == []
    with pytest.raises(ValueError):
        list(extractor.extract_records(0))


def test_batches_and_relationships(rows):
    rows.execute(sessions.insert(), {"session_id": 7, "import_file_id": 11})
    rows.execute(gaze_samples.insert(), {
        "sample_id": 9, "session_id": 7, "raw_id": 12, "system_timestamp": 2**56 + 1
    })
    rows.execute(eye_measurements.insert(), [
        {"sample_id": 9, "eye": side, "gaze_x": 0.125, "gaze_valid": False}
        for side in ("R", "L")
    ])
    parent, sample, left, right = extractor.extract_records(1)
    assert parent["table"] == "processed.sessions"
    assert parent["records"][0]["ended_at"] is None
    assert sample["foreign_keys"]["session_id"] == "processed.sessions.session_id"
    assert sample["records"][0]["session_id"] == parent["records"][0]["session_id"] == 7
    assert sample["records"][0]["system_timestamp"] == 2**56 + 1
    assert left["primary_key"] == ["sample_id", "eye"]
    assert left["foreign_keys"]["sample_id"] == "processed.gaze_samples.sample_id"
    assert left["records"][0]["sample_id"] == sample["records"][0]["sample_id"] == 9
    assert [b["records"][0]["eye"] for b in (left, right)] == ["L", "R"]
    assert left["records"][0]["gaze_x"] == 0.125
    assert left["records"][0]["gaze_valid"] is False


def test_preview(monkeypatch, tmp_path, capsys):
    path = tmp_path / "preview.json"
    monkeypatch.setattr(sys, "argv", ["extract_sql", "--preview", str(path)])
    monkeypatch.setattr(extract_sql, "verify_connection", lambda: None)
    moment = datetime(2026, 1, 1, tzinfo=timezone.utc)
    record = {"started_at": moment, "ended_at": None}
    batches = [
        {"table": sessions.fullname, "records": [record] * 3},
        {"table": sessions.fullname, "records": [record] * 3},
        {"table": eye_measurements.fullname, "records": [{"gaze_x": float("nan")}]},
    ]
    monkeypatch.setattr(extract_sql, "extract_records", lambda size: batches)
    assert extract_sql.main() == 0
    data = json.loads(path.read_text())
    assert data[sessions.fullname] == [{"started_at": moment.isoformat(), "ended_at": None}] * 5
    assert data[eye_measurements.fullname][0]["gaze_x"] == "nan"
    assert "processed.sessions: 6" in capsys.readouterr().out
    assert extract_sql.main() == 1


def test_imports_are_lazy(monkeypatch):
    from importlib import reload

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected connection on import")

    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr("sqlalchemy.create_engine", forbidden)
    with monkeypatch.context() as patch:
        patch.setattr(connection, "get_engine", forbidden)
        reload(extractor)
        reload(extract_sql)
