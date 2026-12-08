from database import row_to_dict, rows_to_dicts


def create_category(conn, owner_id, name):
    cur = conn.execute("INSERT INTO categories (owner_id, name) VALUES (?, ?)", (owner_id, name))
    return get_category(conn, owner_id, cur.lastrowid)


def get_category(conn, owner_id, category_id):
    row = conn.execute(
        "SELECT * FROM categories WHERE id = ? AND owner_id = ?", (category_id, owner_id)
    ).fetchone()
    return row_to_dict(row)


def get_by_name(conn, owner_id, name):
    row = conn.execute(
        "SELECT * FROM categories WHERE owner_id = ? AND name = ?", (owner_id, name)
    ).fetchone()
    return row_to_dict(row)


def list_categories(conn, owner_id):
    rows = conn.execute(
        "SELECT * FROM categories WHERE owner_id = ? ORDER BY name", (owner_id,)
    ).fetchall()
    return rows_to_dicts(rows)


def update_category(conn, owner_id, category_id, name):
    conn.execute(
        "UPDATE categories SET name = ? WHERE id = ? AND owner_id = ?", (name, category_id, owner_id)
    )
    return get_category(conn, owner_id, category_id)


def delete_category(conn, owner_id, category_id):
    conn.execute("DELETE FROM categories WHERE id = ? AND owner_id = ?", (category_id, owner_id))


def count_products(conn, owner_id, category_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM products WHERE owner_id = ? AND category_id = ?",
        (owner_id, category_id),
    ).fetchone()
    return row["n"]
