"""JWT creation and validation (PyJWT, HS256).

Claims: user_id, iat, exp. Expiry is 2 hours by default.
"""
from datetime import datetime, timedelta, timezone

import jwt

from config import JWT_ALGORITHM, JWT_EXPIRY_HOURS, JWT_SECRET


def create_token(user_id: int, secret: str | None = None, expiry_hours: float | None = None) -> str:
    now = datetime.now(timezone.utc)
    hours = JWT_EXPIRY_HOURS if expiry_hours is None else expiry_hours
    payload = {
        "user_id": int(user_id),
        "iat": now,
        "exp": now + timedelta(hours=hours),
    }
    return jwt.encode(payload, secret or JWT_SECRET, algorithm=JWT_ALGORITHM)


def validate_token(token, secret: str | None = None) -> dict:
    """Return {'user_id': int} or raise ValueError for missing/expired/tampered tokens."""
    if not token or not isinstance(token, str):
        raise ValueError("Missing token.")
    try:
        payload = jwt.decode(token, secret or JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token.")
    user_id = payload.get("user_id")
    if not user_id:
        raise ValueError("Invalid token.")
    return {"user_id": int(user_id)}
