from database import row_to_dict, rows_to_dicts


def create_product(conn, owner_id, sku, name, category_id, supplier_id, unit_price, current_stock, min_stock, lead_time_days):
    cur = conn.execute(
        """INSERT INTO products (owner_id, sku, name, category_id, supplier_id, unit_price,
               current_stock, min_stock, lead_time_days)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (owner_id, sku, name, category_id, supplier_id, unit_price, current_stock, min_stock, lead_time_days),
    )
    return get_product(conn, owner_id, cur.lastrowid)


def get_product(conn, owner_id, product_id):
    row = conn.execute(
        "SELECT * FROM products WHERE id = ? AND owner_id = ?", (product_id, owner_id)
    ).fetchone()
    return row_to_dict(row)


def get_by_sku(conn, owner_id, sku):
    row = conn.execute(
        "SELECT * FROM products WHERE owner_id = ? AND sku = ?", (owner_id, sku)
    ).fetchone()
    return row_to_dict(row)


def list_products(conn, owner_id):
    rows = conn.execute(
        """SELECT p.*, c.name AS category_name, s.name AS supplier_name
           FROM products p LEFT JOIN categories c ON p.category_id = c.id
           LEFT JOIN suppliers s ON p.supplier_id = s.id
           WHERE p.owner_id = ? ORDER BY p.name""",
        (owner_id,),
    ).fetchall()
    return rows_to_dicts(rows)


def update_product(conn, owner_id, product_id, **fields):
    allowed = {"sku", "name", "category_id", "supplier_id", "unit_price", "current_stock", "min_stock", "lead_time_days"}
    sets, values = [], []
    for key, value in fields.items():
        if key in allowed:
            sets.append(f"{key} = ?")
            values.append(value)
    if not sets:
        return get_product(conn, owner_id, product_id)
    sets.append("updated_at = datetime('now')")
    values.extend([product_id, owner_id])
    conn.execute(f"UPDATE products SET {', '.join(sets)} WHERE id = ? AND owner_id = ?", values)
    return get_product(conn, owner_id, product_id)


def update_stock(conn, owner_id, product_id, new_stock):
    conn.execute(
        "UPDATE products SET current_stock = ?, updated_at = datetime('now') WHERE id = ? AND owner_id = ?",
        (new_stock, product_id, owner_id),
    )


def delete_product(conn, owner_id, product_id):
    conn.execute("DELETE FROM products WHERE id = ? AND owner_id = ?", (product_id, owner_id))
