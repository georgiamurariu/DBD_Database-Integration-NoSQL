"""Exercise FastAPI without opening database connections."""

from unittest.mock import MagicMock

import pytest
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from fastapi.testclient import TestClient

from app.api import services
from app.mongodb.connection import TargetError
from app.main import app


def test_settings_without_credentials(monkeypatch, tmp_path):
    from app.config.settings import Settings

    monkeypatch.chdir(tmp_path)
    for name in ("SQL_DATABASE_URL", "MONGODB_URI", "MONGODB_DATABASE"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    settings = Settings()
    assert settings.sql_database_url is None
    assert settings.mongodb_uri is None
    assert settings.mongodb_database is None


def test_root():
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["docs"] == "/docs"


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_swagger():
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        assert {"/", "/health"} <= client.get("/openapi.json").json()["paths"].keys()


BASE = "/api/gaze-samples"
SESSION = dict(_id=7, source="EyeTrackDB", session_id=7, import_file_id=1,
               device_id=None, participant_id=None, task_id=None, started_at=None, ended_at=None)
MIGRATED = dict(_id=9, source="EyeTrackDB", session_id=7, sample_id=9, raw_id=3,
                system_timestamp=2**56 + 1, device_timestamp=None, callback_timestamp=None,
                eye_measurements=[{"sample_id": 9, "eye": "R"}])


@pytest.fixture
def api(monkeypatch):
    sessions, samples = MagicMock(), MagicMock()
    sessions.find_one.return_value = SESSION
    samples.find_one.return_value = MIGRATED
    monkeypatch.setattr(services, "get_collections", lambda: (sessions, samples))
    monkeypatch.setattr(services, "verify_connection", MagicMock())
    with TestClient(app) as client:
        yield client, sessions, samples


def test_health_and_errors(api):
    client, sessions, samples = api
    assert client.get("/health/mongodb").status_code == 200
    services.verify_connection.assert_called_once()
    services.verify_connection.side_effect = TargetError("private")
    samples.find_one.side_effect = ConnectionFailure("private")
    for path in ("/health/mongodb", BASE + "/9"):
        response = client.get(path)
        assert response.status_code == 503 and "private" not in response.text
    samples.insert_one.side_effect = DuplicateKeyError("private")
    response = client.post(BASE, json={"session_id": 7})
    assert response.status_code == 409 and "private" not in response.text


def test_api_lifecycle(api):
    client, sessions, samples = api
    response = client.post(BASE, json={
        "session_id": 7, "callback_timestamp": "2026-03-01T10:00:00.123456+02:00",
        "eye_measurements": [{"eye": "R"}, {"eye": "L", "gaze_x": -1.5}],
    })
    assert response.status_code == 201
    doc = samples.insert_one.call_args.args[0]
    key = doc["_id"]
    assert isinstance(key, ObjectId) and doc["source"] == "API"
    assert "sample_id" not in doc and "raw_id" not in doc
    assert response.json() == {**doc, "_id": str(key)}
    assert doc["callback_timestamp"] == "2026-03-01T08:00:00.123456+00:00"
    assert [eye["eye"] for eye in doc["eye_measurements"]] == ["L", "R"]
    sessions.find_one.assert_called_once_with({"_id": 7})
    path = BASE + "/" + str(key)
    samples.find_one.return_value = doc
    assert client.get(path).json() == response.json()
    samples.find_one.assert_called_once_with({"_id": key})
    changes = {"callback_timestamp": None, "system_timestamp": 2**56 + 1}
    samples.find_one_and_update.return_value = {**doc, **changes}
    assert client.patch(path, json=changes).json() == {**response.json(), **changes}
    owned = {"_id": key, "source": "API"}
    samples.find_one_and_update.assert_called_once_with(
        owned, {"$set": changes}, return_document=ReturnDocument.AFTER
    )
    samples.delete_one.return_value.deleted_count = 1
    deleted = client.delete(path)
    assert deleted.status_code == 204 and deleted.content == b""
    samples.delete_one.assert_called_once_with(owned)


def test_paging_and_sessions(api):
    client, sessions, samples = api
    assert client.get("/api/sessions/7").json() == SESSION
    sessions.find.return_value.sort.return_value.skip.return_value.limit.return_value = [SESSION]
    sessions.count_documents.return_value = 1
    assert client.get("/api/sessions").json() == dict(items=[SESSION], total=1, limit=20, offset=0)
    cursor = samples.find.return_value
    cursor.sort.return_value = cursor.skip.return_value = cursor
    cursor.limit.return_value = [MIGRATED]
    samples.count_documents.return_value = 5
    page = client.get(BASE + "?session_id=7&source=EyeTrackDB&limit=1&offset=2").json()
    assert page == dict(items=[MIGRATED], total=5, limit=1, offset=2)
    query = {"session_id": 7, "source": "EyeTrackDB"}
    samples.find.assert_called_once_with(query)
    samples.count_documents.assert_called_once_with(query)
    cursor.sort.assert_called_once_with("_id", 1)
    cursor.skip.assert_called_once_with(2)
    cursor.limit.assert_called_once_with(1)
    cursor.limit.return_value = []
    assert client.get(BASE).json()["items"] == []


@pytest.mark.parametrize("exists", [True, False])
def test_read_and_protection(api, exists):
    client, _, samples = api
    samples.find_one.return_value = MIGRATED if exists else None
    samples.find_one_and_update.return_value = None
    samples.delete_one.return_value.deleted_count = 0
    path = BASE + "/9"
    read = client.get(path)
    samples.find_one.assert_called_once_with({"_id": 9})
    if exists:
        assert read.json() == MIGRATED
    else:
        assert read.status_code == 404
    expected = 409 if exists else 404
    assert client.patch(path, json={"eye_measurements": []}).status_code == expected
    assert client.delete(path).status_code == expected
    for operation in (samples.delete_one, samples.find_one_and_update):
        assert operation.call_args.args[0] == {"_id": 9, "source": "API"}


def test_missing_session(api):
    client, sessions, samples = api
    sessions.find_one.return_value = None
    assert client.get("/api/sessions/8").status_code == 404
    assert client.post(BASE, json={"session_id": 8}).status_code == 404
    assert client.patch(BASE + "/" + str(ObjectId()), json={"session_id": 8}).status_code == 404
    samples.insert_one.assert_not_called()
    samples.find_one_and_update.assert_not_called()


@pytest.mark.parametrize("suffix", [
    "/bad", "/0", "/-1", "/9223372036854775808", "?limit=101", "?limit=0",
    "?offset=-1", "?session_id=0", "?source=unknown",
])
def test_invalid_parameters(api, suffix):
    assert api[0].get(BASE + suffix).status_code == 422


@pytest.mark.parametrize("fields", [
    {"_id": 9}, {"sample_id": 9}, {"raw_id": 4}, {"source": "API"}, {"$set": {}},
    {"session_id": None}, {"session_id": True}, {"session_id": -1},
    {"callback_timestamp": "2026-01-01T00:00:00"}, {"system_timestamp": 2**63},
    {"device_timestamp": 1.5}, {"eye_measurements": None},
    {"eye_measurements": [{"eye": "L"}] * 2}, {"eye_measurements": [{"eye": "R"}] * 3},
    {"eye_measurements": [{"eye": "left"}]}, {"eye_measurements": [{"eye": "L", "sample_id": 9}]},
    {"eye_measurements": [{"eye": "R", "gaze_x": "nan"}]},
])
def test_invalid_bodies(api, fields):
    client, _, samples = api
    assert client.post(BASE, json={"session_id": 7, **fields}).status_code == 422
    assert client.patch(BASE + "/9", json=fields).status_code == 422
    samples.insert_one.assert_not_called()
    samples.find_one_and_update.assert_not_called()


def test_empty_bodies(api):
    assert api[0].post(BASE, json={}).status_code == 422
    assert api[0].patch(BASE + "/9", json={}).status_code == 422


def test_unconfigured_mongodb(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in ("MONGODB_URI", "MONGODB_DATABASE", "SQL_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health/mongodb").status_code == 503
        assert client.get(BASE).status_code == 503
