from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
  database_url: str = "postgresql+asyncpg://tutor:tutor@localhost:5432/tutor"
  database_url_unpooled: str | None = None
  jwt_secret_key: str = "development-only-change-me-use-a-long-random-key"
  access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
  algorithm: str = "HS256"
  llm_provider: str | None = None
  llm_api_key: str | None = None
  groq_api_key: str | None = None
  groq_model: str = "llama-3.3-70b-versatile"
  embedding_model: str | None = None
  cors_origins: list[str] = ["http://localhost:5173",
                             "https://workers.dev"]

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
