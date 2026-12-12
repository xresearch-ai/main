from pathlib import Path
from typing import Annotated

from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    postgres_user: Annotated[str, Field(min_length=1)] = "xr_drpg"
    postgres_password: SecretStr | None = None
    postgres_db: Annotated[str, Field(min_length=1)] = "xr_drpg"
    postgres_host: Annotated[str, Field(min_length=1)] = "127.0.0.1"
    postgres_port: Annotated[int, Field(ge=1, le=65535)] = 55432
    jwt_secret: SecretStr | None = None
    access_token_ttl_minutes: PositiveInt = 30
    dataset_dir: Path = Path("data/dataset")
    model_dir: Path = Path("artifacts/models/logreg-v1")

    @property
    def database_url(self) -> URL | None:
        if not self.postgres_password:
            return None
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
