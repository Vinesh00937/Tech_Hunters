"""Registration and login. Passwords are bcrypt-hashed, never stored in plaintext."""
from auth.hashing import hash_password, verify_password
from auth.jwt_service import create_token
from database import get_connection
from repositories import user_repo


def register(db_path, name, email, password):
    name = (name or "").strip()
    email = (email or "").strip().lower()
    if len(name) < 2:
        raise ValueError("Name must be at least 2 characters long.")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Enter a valid email address.")
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    conn = get_connection(db_path)
    try:
        if user_repo.get_user_by_email(conn, email):
            raise ValueError("An account with this email already exists.")
        user = user_repo.create_user(conn, name, email, hash_password(password))
        conn.commit()
        return user_repo.public_user(user)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def login(db_path, email, password):
    email = (email or "").strip().lower()
    if "@" not in email or not password:
        raise ValueError("Enter a valid email and password.")
    conn = get_connection(db_path)
    try:
        user = user_repo.get_user_by_email(conn, email)
        if not user or not verify_password(password, user["password_hash"]):
            raise ValueError("Invalid email or password.")
        token = create_token(user["id"])
        return user_repo.public_user(user), token
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
