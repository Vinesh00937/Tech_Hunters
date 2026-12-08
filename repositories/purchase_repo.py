from database import row_to_dict, rows_to_dicts


def create_purchase(conn, owner_id, product_id, supplier_id, quantity, unit_cost, purchase_date):
    cur = conn.execute(
        """INSERT INTO purchases (owner_id, product_id, supplier_id, quantity, unit_cost, purchase_date)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (owner_id, product_id, supplier_id, quantity, unit_cost, purchase_date),
    )
    row = conn.execute("SELECT * FROM purchases WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


def list_purchases(conn, owner_id):
    rows = conn.execute(
        """SELECT pu.*, p.name AS product_name, p.sku AS sku, s.name AS supplier_name
           FROM purchases pu JOIN products p ON pu.product_id = p.id
           JOIN suppliers s ON pu.supplier_id = s.id
           WHERE pu.owner_id = ? ORDER BY pu.purchase_date DESC, pu.id DESC""",
        (owner_id,),
    ).fetchall()
    return rows_to_dicts(rows)


def count_by_product(conn, owner_id, product_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM purchases WHERE owner_id = ? AND product_id = ?",
        (owner_id, product_id),
    ).fetchone()
    return row["n"]
