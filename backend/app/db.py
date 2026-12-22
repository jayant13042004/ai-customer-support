from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr = SecretStr(
        "postgresql+psycopg://demo:demo@localhost:55432/demo"
    )
    admin_token: SecretStr = SecretStr("")
    provider: Literal["fake", "gemini", "groq"] = "fake"
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-flash-lite-latest"
    groq_model: str = "openai/gpt-oss-20b"
    ui_origin: str = "http://localhost:5173"


cfg = Settings()
url = cfg.database_url.get_secret_value().replace(
    "postgresql://", "postgresql+psycopg://", 1
)
engine = create_engine(
    url,
    pool_pre_ping=True,
    pool_size=4,
    max_overflow=4,
    connect_args={"connect_timeout": 5, "prepare_threshold": None},
)


def rows(conn, sql, **kw):
    return [dict(r) for r in conn.execute(text(sql), kw).mappings()]


def one(conn, sql, **kw):
    return next(iter(rows(conn, sql, **kw)), None)


def run(conn, sql, **kw):
    conn.execute(text(sql), kw)
