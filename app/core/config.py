from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    postgres_user: Annotated[str, Field(min_length=1)] = "postgres"
    postgres_password: SecretStr
    postgres_db: Annotated[str, Field(min_length=1)] = "postgres"
    postgres_host: Annotated[str, Field(min_length=1)] = "127.0.0.1"
    postgres_port: Annotated[int, Field(ge=1, le=65535)] = 55432
    jwt_secret: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_ttl_minutes: PositiveInt = 30
    dataset_dir: Path = Path("data/dataset")
    model_dir: Path = Path("artifacts/models/logreg-v1")

    @field_validator("postgres_password")
    @classmethod
    def validate_postgres_password(cls, password: SecretStr) -> SecretStr:
        if not password.get_secret_value().strip():
            raise ValueError("POSTGRES_PASSWORD must not be blank")
        return password

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, secret: SecretStr) -> SecretStr:
        if len(secret.get_secret_value().strip().encode()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 bytes")
        return secret

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
