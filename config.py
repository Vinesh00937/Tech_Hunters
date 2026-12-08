"""Configuration for Smart Inventory System.

JWT secret: set JWT_SECRET in the environment or in a local .env file
(copy .env.example to .env). If neither is set, a random 32-byte secret
is generated for this run only — logins do not survive a restart, but
nobody can forge a token from the public source code. The old fallback
"dev-secret-change-me" was public in the repo, so anyone with the code
could have forged a JWT for any user. Never commit a real secret.
"""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.getenv("INVENTORY_DB", str(BASE_DIR / "inventory.db"))


_PLACEHOLDERS = {"", "your-secret-here", "change-me", "dev-secret-change-me"}


def _load_secret() -> str:
    env_secret = os.getenv("JWT_SECRET")
    if env_secret and env_secret.strip() not in _PLACEHOLDERS:
        return env_secret
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line.startswith("JWT_SECRET="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                if value and value not in _PLACEHOLDERS:
                    return value
    return secrets.token_hex(32)


JWT_SECRET = _load_secret()
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 2
