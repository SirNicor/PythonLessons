from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "sqlite+aiosqlite:///./movies.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    APP_ENV: str = "development"
    CACHE_TTL: int = 60


settings = Settings()