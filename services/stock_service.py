from database import get_connection
from repositories import movement_repo, product_repo


def is_low_stock(product):
    return product["current_stock"] <= product["min_stock"]


def low_stock_products(db_path, owner_id):
    return [p for p in _list(db_path, owner_id) if is_low_stock(p)]


def _list(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        return product_repo.list_products(conn, owner_id)
    finally:
        conn.close()


def list_movements(db_path, owner_id, product_id=None, limit=200, start=None, end=None):
    """Movements, optionally filtered by date (YYYY-MM-DD, inclusive). created_at is 'YYYY-MM-DD HH:MM:SS', so the date part is compared. Used by Reports so movements respect the same From/To period as purchases and sales (FR-10 / NFR-04)."""
    conn = get_connection(db_path)
    try:
        if product_id:
            product = product_repo.get_product(conn, owner_id, product_id)
            if not product:
                raise PermissionError("Product not found or not owned by you.")
        rows = movement_repo.list_movements(conn, owner_id, product_id, limit)
    finally:
        conn.close()
    if start:
        rows = [r for r in rows if str(r.get("created_at", ""))[:10] >= str(start)]
    if end:
        rows = [r for r in rows if str(r.get("created_at", ""))[:10] <= str(end)]
    return rows


def recompute_stock(db_path, owner_id, product_id):
    """Stock derived from movements. Must equal products.current_stock."""
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        return movement_repo.sum_changes(conn, owner_id, product_id)
    finally:
        conn.close()


def get_stock_summary(db_path, owner_id):
    products = _list(db_path, owner_id)
    total_value = sum(p["current_stock"] * p["unit_price"] for p in products)
    low = [p for p in products if is_low_stock(p)]
    return {
        "total_products": len(products),
        "total_stock_units": sum(p["current_stock"] for p in products),
        "inventory_value": round(total_value, 2),
        "low_stock_count": len(low),
        "low_stock": low,
    }
