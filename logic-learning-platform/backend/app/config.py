from pydantic_settings import BaseSettings
from functools import lru_cache
import warnings


class Settings(BaseSettings):
    # Application
    app_name: str = "Logic Learning Platform"
    debug: bool = False

    # Database (override in .env for production)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/logic_platform"

    # Authentication - MUST be set in .env for production!
    jwt_secret: str = "INSECURE-DEFAULT-CHANGE-IN-PRODUCTION"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Claude AI - Set your API key in .env file
    # Get your key at: https://console.anthropic.com/
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-20250514"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"
        # Don't allow extra fields (catches typos in .env)
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()

    # Warn about insecure defaults in non-debug mode
    if not settings.debug:
        if "INSECURE" in settings.jwt_secret:
            warnings.warn(
                "JWT_SECRET is using insecure default! Set JWT_SECRET in .env file.",
                UserWarning
            )
        if not settings.anthropic_api_key:
            warnings.warn(
                "ANTHROPIC_API_KEY not set. AI features will not work. "
                "Set ANTHROPIC_API_KEY in .env file.",
                UserWarning
            )

    return settings


settings = get_settings()
