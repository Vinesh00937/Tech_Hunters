from database import row_to_dict, rows_to_dicts


def create_movement(conn, owner_id, product_id, movement_type, quantity_change, stock_after, reference_id=None, reference_type=""):
    cur = conn.execute(
        """INSERT INTO stock_movements (owner_id, product_id, movement_type, quantity_change,
               stock_after, reference_id, reference_type)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (owner_id, product_id, movement_type, quantity_change, stock_after, reference_id, reference_type),
    )
    row = conn.execute("SELECT * FROM stock_movements WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


def list_movements(conn, owner_id, product_id=None, limit=200):
    if product_id:
        rows = conn.execute(
            """SELECT m.*, p.name AS product_name FROM stock_movements m
               JOIN products p ON m.product_id = p.id
               WHERE m.owner_id = ? AND m.product_id = ? ORDER BY m.id DESC LIMIT ?""",
            (owner_id, product_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT m.*, p.name AS product_name FROM stock_movements m
               JOIN products p ON m.product_id = p.id
               WHERE m.owner_id = ? ORDER BY m.id DESC LIMIT ?""",
            (owner_id, limit),
        ).fetchall()
    return rows_to_dicts(rows)


def sum_changes(conn, owner_id, product_id):
    row = conn.execute(
        "SELECT COALESCE(SUM(quantity_change), 0) AS total FROM stock_movements WHERE owner_id = ? AND product_id = ?",
        (owner_id, product_id),
    ).fetchone()
    return int(row["total"])
