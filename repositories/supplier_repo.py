from database import row_to_dict, rows_to_dicts


def create_supplier(conn, owner_id, name, phone="", email="", address=""):
    cur = conn.execute(
        "INSERT INTO suppliers (owner_id, name, phone, email, address) VALUES (?, ?, ?, ?, ?)",
        (owner_id, name, phone, email, address),
    )
    return get_supplier(conn, owner_id, cur.lastrowid)


def get_supplier(conn, owner_id, supplier_id):
    row = conn.execute(
        "SELECT * FROM suppliers WHERE id = ? AND owner_id = ?", (supplier_id, owner_id)
    ).fetchone()
    return row_to_dict(row)


def list_suppliers(conn, owner_id):
    rows = conn.execute(
        "SELECT * FROM suppliers WHERE owner_id = ? ORDER BY name", (owner_id,)
    ).fetchall()
    return rows_to_dicts(rows)


def update_supplier(conn, owner_id, supplier_id, name, phone="", email="", address=""):
    conn.execute(
        "UPDATE suppliers SET name=?, phone=?, email=?, address=? WHERE id=? AND owner_id=?",
        (name, phone, email, address, supplier_id, owner_id),
    )
    return get_supplier(conn, owner_id, supplier_id)


def delete_supplier(conn, owner_id, supplier_id):
    conn.execute("DELETE FROM suppliers WHERE id = ? AND owner_id = ?", (supplier_id, owner_id))


def count_products(conn, owner_id, supplier_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM products WHERE owner_id = ? AND supplier_id = ?",
        (owner_id, supplier_id),
    ).fetchone()
    return row["n"]


def count_purchases(conn, owner_id, supplier_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM purchases WHERE owner_id = ? AND supplier_id = ?",
        (owner_id, supplier_id),
    ).fetchone()
    return row["n"]
