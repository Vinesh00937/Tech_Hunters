from database import get_connection
from repositories import purchase_repo, supplier_repo
from utils.validation import require_text


def create_supplier(db_path, owner_id, name, phone="", email="", address=""):
    name = require_text(name, "Supplier name")
    conn = get_connection(db_path)
    try:
        sup = supplier_repo.create_supplier(conn, owner_id, name, phone or "", email or "", address or "")
        conn.commit()
        return sup
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_suppliers(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        sups = supplier_repo.list_suppliers(conn, owner_id)
        for s in sups:
            s["product_count"] = supplier_repo.count_products(conn, owner_id, s["id"])
            s["purchase_count"] = supplier_repo.count_purchases(conn, owner_id, s["id"])
        return sups
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_supplier(db_path, owner_id, supplier_id, name, phone="", email="", address=""):
    name = require_text(name, "Supplier name")
    conn = get_connection(db_path)
    try:
        sup = supplier_repo.get_supplier(conn, owner_id, supplier_id)
        if not sup:
            raise PermissionError("Supplier not found or not owned by you.")
        updated = supplier_repo.update_supplier(conn, owner_id, supplier_id, name, phone or "", email or "", address or "")
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_supplier(db_path, owner_id, supplier_id):
    conn = get_connection(db_path)
    try:
        sup = supplier_repo.get_supplier(conn, owner_id, supplier_id)
        if not sup:
            raise PermissionError("Supplier not found or not owned by you.")
        if supplier_repo.count_products(conn, owner_id, supplier_id) > 0 or supplier_repo.count_purchases(conn, owner_id, supplier_id) > 0:
            raise ValueError("Cannot delete a supplier used by products or purchases.")
        supplier_repo.delete_supplier(conn, owner_id, supplier_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
