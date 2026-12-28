"""Pydantic request/response schemas."""

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    TypeAdapter,
    field_validator,
)

from .security import MAX_PASSWORD_BYTES

_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def canonical_email(value: str) -> str:
    """Normalize an email the same way for storage and login lookups."""
    return _EMAIL_ADAPTER.validate_python(value).lower()


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        # Store one canonical form: 'Dev@Example.com' must not become a second
        # account or lock its owner out at login.
        return canonical_email(value)

    @field_validator("password")
    @classmethod
    def fit_bcrypt_limit(cls, value: str) -> str:
        # bcrypt ignores bytes past 72; reject instead of truncating the secret.
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(
                f"password must be at most {MAX_PASSWORD_BYTES} bytes when UTF-8 encoded"
            )
        return value


class UserOut(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
