"""Application settings, loaded from environment variables or a .env file."""
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_KEYS = {
    "change-me-in-production",
    "replace-with-a-long-random-string",
}


class Settings(BaseSettings):
    app_name: str = "FastAPI Production Starter"
    database_url: str = "sqlite:///./app.db"
    # No insecure fallback: a missing SECRET_KEY must fail startup, not
    # silently sign tokens with a value everyone can read from this file.
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    @field_validator("secret_key")
    @classmethod
    def require_strong_secret(cls, value: str) -> str:
        if value in _INSECURE_SECRET_KEYS or len(value) < 32:
            raise ValueError(
                "SECRET_KEY must be a random value of at least 32 characters; "
                "the documented placeholder is rejected"
            )
        return value


settings = Settings()  # type: ignore[call-arg]
