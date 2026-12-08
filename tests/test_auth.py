import pytest

from auth.auth_service import login, register
from auth.hashing import hash_password, verify_password
from auth.jwt_service import create_token, validate_token
from database import get_connection


def test_password_hashing():
    h = hash_password("Demo1234")
    assert h != "Demo1234"
    assert verify_password("Demo1234", h) is True
    assert verify_password("Wrong1234", h) is False


def test_register_duplicate_email_rejected(db_path, user_a):
    with pytest.raises(ValueError, match="already exists"):
        register(db_path, "Someone Else", "ahmed@test.pk", "Demo1234")


def test_register_invalid_email_and_short_password(db_path):
    with pytest.raises(ValueError):
        register(db_path, "X", "not-an-email", "Demo1234")
    with pytest.raises(ValueError):
        register(db_path, "Valid Name", "new@test.pk", "short")


def test_login_wrong_password_rejected(db_path, user_a):
    with pytest.raises(ValueError, match="Invalid email or password"):
        login(db_path, "ahmed@test.pk", "Wrong1234")


def test_login_returns_jwt_with_user_id(db_path, user_a):
    user, token = login(db_path, "ahmed@test.pk", "Demo1234")
    assert user["id"] == user_a["id"]
    assert "password_hash" not in user
    assert validate_token(token)["user_id"] == user_a["id"]


def test_jwt_expired_rejected(db_path, user_a):
    token = create_token(user_a["id"], expiry_hours=-1)
    with pytest.raises(ValueError, match="expired"):
        validate_token(token)


def test_jwt_tampered_rejected(db_path, user_a):
    _, token = login(db_path, "ahmed@test.pk", "Demo1234")
    with pytest.raises(ValueError, match="Invalid token"):
        validate_token(token + "tampered")


def test_jwt_missing_rejected():
    with pytest.raises(ValueError, match="Missing token"):
        validate_token(None)
    with pytest.raises(ValueError, match="Missing token"):
        validate_token("")


def test_password_never_stored_plaintext(db_path, user_a):
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE id=?", (user_a["id"],)).fetchone()
        assert row["password_hash"] != "Demo1234"
        assert row["password_hash"].startswith("$2b$")
    finally:
        conn.close()
