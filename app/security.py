"""Password hashing and JWT creation/verification."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import settings


# bcrypt only uses the first 72 bytes of a password. Accepting longer input
# would silently truncate it, so a different tail would still authenticate.
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    """Hash a password, rejecting input bcrypt would silently truncate."""
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Password must be at most {MAX_PASSWORD_BYTES} UTF-8 bytes"
        )
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a password, refusing input bcrypt would truncate.

    bcrypt only compares the first 72 bytes, so without this guard a different
    password sharing that prefix would still authenticate.
    """
    encoded = plain_password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded, hashed_password.encode())
    except ValueError:
        return False


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> str | None:
    """Return the token subject (user email), or None if invalid/expired."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except (jwt.PyJWTError, TypeError, ValueError, OverflowError):
        # Malformed exp/sub claims (for example exp: null) raise TypeError or
        # OverflowError from PyJWT rather than PyJWTError. Treat every invalid
        # token the same way instead of turning it into a 500.
        return None
    # PyJWT accepts numeric strings for exp, but RFC 7519 requires a JSON
    # number (NumericDate). Reject strings and booleans before treating the
    # token as a valid, unexpired credential.
    expires_at = payload.get("exp")
    if isinstance(expires_at, bool) or not isinstance(expires_at, (int, float)):
        return None
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        return None
    return subject
