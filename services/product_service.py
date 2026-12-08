from database import get_connection
from repositories import category_repo, movement_repo, product_repo, purchase_repo, sale_repo, supplier_repo
from utils.validation import require_nonnegative_int, require_nonnegative_number, require_text


def create_product(db_path, owner_id, name, sku, category_id, supplier_id, unit_price, opening_stock=0, min_stock=0, lead_time_days=3):
    name = require_text(name, "Product name")
    sku = require_text(sku, "SKU")
    unit_price = require_nonnegative_number(unit_price, "Unit price")
    opening_stock = require_nonnegative_int(opening_stock, "Opening stock")
    min_stock = require_nonnegative_int(min_stock, "Minimum stock")
    lead_time_days = require_nonnegative_int(lead_time_days, "Lead time")
    conn = get_connection(db_path)
    try:
        if not category_repo.get_category(conn, owner_id, category_id):
            raise ValueError("Selected category does not exist or is not owned by you.")
        if supplier_id and not supplier_repo.get_supplier(conn, owner_id, supplier_id):
            raise ValueError("Selected supplier does not exist or is not owned by you.")
        if product_repo.get_by_sku(conn, owner_id, sku):
            raise ValueError("A product with this SKU already exists.")
        product = product_repo.create_product(conn, owner_id, sku, name, category_id, supplier_id or None,
                                              unit_price, opening_stock, min_stock, lead_time_days)
        if opening_stock > 0:
            movement_repo.create_movement(conn, owner_id, product["id"], "OPENING", opening_stock, opening_stock, None, "OPENING")
        conn.commit()
        return product
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_products(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        return product_repo.list_products(conn, owner_id)
    finally:
        conn.close()


def get_product(db_path, owner_id, product_id):
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        return product
    finally:
        conn.close()


_UNSET = object()


def update_product(db_path, owner_id, product_id, name=None, sku=None, category_id=None, supplier_id=_UNSET,
                   unit_price=None, min_stock=None, lead_time_days=None):
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        fields = {}
        if name is not None:
            fields["name"] = require_text(name, "Product name")
        if sku is not None:
            sku = require_text(sku, "SKU")
            existing = product_repo.get_by_sku(conn, owner_id, sku)
            if existing and existing["id"] != product_id:
                raise ValueError("A product with this SKU already exists.")
            fields["sku"] = sku
        if category_id is not None:
            if not category_repo.get_category(conn, owner_id, category_id):
                raise ValueError("Selected category does not exist or is not owned by you.")
            fields["category_id"] = category_id
        if supplier_id is not _UNSET:
            if supplier_id and not supplier_repo.get_supplier(conn, owner_id, supplier_id):
                raise ValueError("Selected supplier does not exist or is not owned by you.")
            fields["supplier_id"] = supplier_id or None
        if unit_price is not None:
            fields["unit_price"] = require_nonnegative_number(unit_price, "Unit price")
        if min_stock is not None:
            fields["min_stock"] = require_nonnegative_int(min_stock, "Minimum stock")
        if lead_time_days is not None:
            fields["lead_time_days"] = require_nonnegative_int(lead_time_days, "Lead time")
        updated = product_repo.update_product(conn, owner_id, product_id, **fields)
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_product(db_path, owner_id, product_id):
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        if purchase_repo.count_by_product(conn, owner_id, product_id) > 0 or sale_repo.count_by_product(conn, owner_id, product_id) > 0:
            raise ValueError("Cannot delete a product with purchase or sales history.")
        conn.execute("DELETE FROM stock_movements WHERE owner_id=? AND product_id=?", (owner_id, product_id))
        product_repo.delete_product(conn, owner_id, product_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
