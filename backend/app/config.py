from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: SecretStr | None = None
    db_host: str | None = None
    db_port: int = 5432
    db_name: str | None = None
    db_user: str | None = None
    db_password: SecretStr | None = None

    @model_validator(mode="after")
    def require_connection(self) -> "Settings":
        if self.database_url is None and not all((self.db_host, self.db_name, self.db_user, self.db_password)):
            raise ValueError("Set DATABASE_URL or all of DB_HOST, DB_NAME, DB_USER, and DB_PASSWORD")
        return self

    def postgres_url(self) -> URL:
        if self.database_url is None:
            return URL.create(
                "postgresql+psycopg",
                username=self.db_user,
                password=self.db_password.get_secret_value() if self.db_password else None,
                host=self.db_host,
                port=self.db_port,
                database=self.db_name,
            )
        url = make_url(self.database_url.get_secret_value())
        if url.drivername in {"postgres", "postgresql"}:
            return url.set(drivername="postgresql+psycopg")
        if url.drivername != "postgresql+psycopg":
            raise ValueError("DATABASE_URL must point to PostgreSQL using psycopg")
        return url
