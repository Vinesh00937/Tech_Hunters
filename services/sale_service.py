"""Sale = stock-out. Rejects insufficient stock BEFORE any write; one transaction."""
from database import get_connection
from repositories import movement_repo, product_repo, sale_repo
from utils.validation import normalise_date, require_nonnegative_number, require_positive_int


def create_sale(db_path, owner_id, product_id, quantity, unit_price, sale_date, reference=""):
    quantity = require_positive_int(quantity, "Quantity")
    unit_price = require_nonnegative_number(unit_price, "Unit price")
    sale_date = normalise_date(sale_date, "Sale date")
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        if quantity > product["current_stock"]:
            raise ValueError(
                f"Insufficient stock for {product['name']}: available {product['current_stock']}, requested {quantity}."
            )
        sale = sale_repo.create_sale(conn, owner_id, product_id, quantity, unit_price, sale_date, reference or "")
        new_stock = product["current_stock"] - quantity
        product_repo.update_stock(conn, owner_id, product_id, new_stock)
        movement_repo.create_movement(conn, owner_id, product_id, "SALE", -quantity, new_stock, sale["id"], "SALE")
        conn.commit()
        return sale
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_sales(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        return sale_repo.list_sales(conn, owner_id)
    finally:
        conn.close()
