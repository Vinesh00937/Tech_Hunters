from database import row_to_dict, rows_to_dicts


def create_sale(conn, owner_id, product_id, quantity, unit_price, sale_date, reference=""):
    cur = conn.execute(
        """INSERT INTO sales (owner_id, product_id, quantity, unit_price, sale_date, reference)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (owner_id, product_id, quantity, unit_price, sale_date, reference),
    )
    row = conn.execute("SELECT * FROM sales WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


def list_sales(conn, owner_id):
    rows = conn.execute(
        """SELECT sa.*, p.name AS product_name, p.sku AS sku
           FROM sales sa JOIN products p ON sa.product_id = p.id
           WHERE sa.owner_id = ? ORDER BY sa.sale_date DESC, sa.id DESC""",
        (owner_id,),
    ).fetchall()
    return rows_to_dicts(rows)


def count_by_product(conn, owner_id, product_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM sales WHERE owner_id = ? AND product_id = ?",
        (owner_id, product_id),
    ).fetchone()
    return row["n"]


def total_sold_last_days(conn, owner_id, product_id, days=30):
    row = conn.execute(
        """SELECT COALESCE(SUM(quantity), 0) AS total FROM sales
           WHERE owner_id = ? AND product_id = ? AND sale_date >= date('now', ?)""",
        (owner_id, product_id, f"-{days} days"),
    ).fetchone()
    return int(row["total"])
