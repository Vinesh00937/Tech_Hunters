"""Purchase = stock-in. One DB transaction: purchase + stock update + movement."""
from database import get_connection
from repositories import movement_repo, product_repo, purchase_repo, supplier_repo
from utils.validation import normalise_date, require_nonnegative_number, require_positive_int


def create_purchase(db_path, owner_id, product_id, supplier_id, quantity, unit_cost, purchase_date):
    quantity = require_positive_int(quantity, "Quantity")
    unit_cost = require_nonnegative_number(unit_cost, "Unit cost")
    purchase_date = normalise_date(purchase_date, "Purchase date")
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        supplier = supplier_repo.get_supplier(conn, owner_id, supplier_id)
        if not supplier:
            raise ValueError("Selected supplier does not exist or is not owned by you.")
        purchase = purchase_repo.create_purchase(conn, owner_id, product_id, supplier_id, quantity, unit_cost, purchase_date)
        new_stock = product["current_stock"] + quantity
        product_repo.update_stock(conn, owner_id, product_id, new_stock)
        movement_repo.create_movement(conn, owner_id, product_id, "PURCHASE", quantity, new_stock, purchase["id"], "PURCHASE")
        conn.commit()
        return purchase
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_purchases(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        return purchase_repo.list_purchases(conn, owner_id)
    finally:
        conn.close()
