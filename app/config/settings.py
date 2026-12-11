"""Load configuration on demand from the environment or a local .env file."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Database credentials are optional until a database operation is requested."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    sql_database_url: SecretStr | None = None
    mongodb_uri: SecretStr | None = None
    mongodb_database: str | None = None
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_env: str = "development"
