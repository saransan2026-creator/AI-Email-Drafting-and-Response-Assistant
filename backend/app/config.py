from typing import Literal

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
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1-mini"
    ai_provider: Literal["openai", "ollama", "gemini"] = "ollama"
    use_gemini: bool | None = None
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma3:4b"
    use_aws_bedrock: bool | None = None
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "amazon.nova-micro-v1:0"
    aws_profile: str | None = None
    aws_access_key_id: str | None = None
    aws_secret_access_key: SecretStr | None = None
    aws_session_token: SecretStr | None = None

    @model_validator(mode="after")
    def require_connection(self) -> "Settings":
        if self.database_url is None and not all((self.db_host, self.db_name, self.db_user, self.db_password)):
            raise ValueError("Set DATABASE_URL or all of DB_HOST, DB_NAME, DB_USER, and DB_PASSWORD")
        if self.use_gemini is True and self.use_aws_bedrock is True:
            raise ValueError("Set only one of USE_GEMINI and USE_AWS_BEDROCK to true")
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
