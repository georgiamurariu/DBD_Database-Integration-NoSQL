"""Exercise the public skeleton without database configuration."""

from fastapi.testclient import TestClient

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
