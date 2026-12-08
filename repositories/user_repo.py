from database import row_to_dict, rows_to_dicts


def create_user(conn, name, email, password_hash):
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash),
    )
    return get_user_by_id(conn, cur.lastrowid)


def get_user_by_email(conn, email):
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
    return row_to_dict(row)


def get_user_by_id(conn, user_id):
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return row_to_dict(row)


def public_user(user):
    if not user:
        return None
    return {k: v for k, v in user.items() if k != "password_hash"}
