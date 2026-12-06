import json
from pathlib import Path
from typing import Annotated, Any

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://personal-tutor-frontend.vidhatrihr.workers.dev",
]
DEFAULT_CORS_ORIGIN_REGEX = (
    r"^https://([a-z0-9-]+-)?personal-tutor-frontend\.vidhatrihr\.workers\.dev$"
)


DEFAULT_MODEL_NAMES = {
    "groq_model": "openai/gpt-oss-20b",
    "cloudflare_vision_model": "@cf/meta/llama-3.2-11b-vision-instruct",
}


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://tutor:tutor@localhost:5432/tutor"
    database_url_unpooled: str | None = None
    jwt_secret_key: str = "development-only-change-me-use-a-long-random-key"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    algorithm: str = "HS256"
    llm_provider: str | None = None
    llm_api_key: str | None = None
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    cloudflare_account_id: str | None = None
    cloudflare_api_token: str | None = None
    cloudflare_vision_model: str = "@cf/meta/llama-3.2-11b-vision-instruct"
    embedding_model: str | None = None
    cors_origins: Annotated[list[str], NoDecode] = list(DEFAULT_CORS_ORIGINS)
    cors_origin_regex: str | None = DEFAULT_CORS_ORIGIN_REGEX

    @field_validator(
        "llm_api_key",
        "groq_api_key",
        "cloudflare_account_id",
        "cloudflare_api_token",
        mode="before",
    )
    @classmethod
    def _clean_optional_secret(cls, value: Any) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().strip("\"'").strip()
        return cleaned or None

    @field_validator("groq_model", "cloudflare_vision_model", mode="before")
    @classmethod
    def _clean_model_name(cls, value: Any, info: ValidationInfo) -> str:
        default = DEFAULT_MODEL_NAMES[info.field_name]
        if value is None:
            return default
        cleaned = str(value).strip().strip("\"'").strip()
        return cleaned or default

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> list[str]:
        if value is None:
            return list(DEFAULT_CORS_ORIGINS)
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be an array")
                items = parsed
            else:
                items = raw.split(",")
        elif isinstance(value, (list, tuple, set)):
            items = list(value)
        else:
            raise TypeError("CORS_ORIGINS must be a list or comma-separated string")

        return [str(item).strip().rstrip("/") for item in items if str(item).strip()]

    @field_validator("cors_origin_regex", mode="before")
    @classmethod
    def _normalize_cors_origin_regex(cls, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @property
    def database_connection_url(self) -> str:
        return self.database_url_unpooled or self.database_url

    model_config = SettingsConfigDict(
        env_file=(
            BACKEND_DIR / ".env",
            PROJECT_ROOT / ".env",
            PROJECT_ROOT / ".env.local",
        ),
        extra="ignore",
    )


settings = Settings()
