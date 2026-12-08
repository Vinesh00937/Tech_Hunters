from database import get_connection
from repositories import category_repo
from utils.validation import require_text


def create_category(db_path, owner_id, name):
    name = require_text(name, "Category name")
    conn = get_connection(db_path)
    try:
        if category_repo.get_by_name(conn, owner_id, name):
            raise ValueError("This category already exists.")
        cat = category_repo.create_category(conn, owner_id, name)
        conn.commit()
        return cat
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_categories(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        cats = category_repo.list_categories(conn, owner_id)
        for c in cats:
            c["product_count"] = category_repo.count_products(conn, owner_id, c["id"])
        return cats
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_category(db_path, owner_id, category_id, name):
    name = require_text(name, "Category name")
    conn = get_connection(db_path)
    try:
        cat = category_repo.get_category(conn, owner_id, category_id)
        if not cat:
            raise PermissionError("Category not found or not owned by you.")
        existing = category_repo.get_by_name(conn, owner_id, name)
        if existing and existing["id"] != category_id:
            raise ValueError("This category already exists.")
        updated = category_repo.update_category(conn, owner_id, category_id, name)
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_category(db_path, owner_id, category_id):
    conn = get_connection(db_path)
    try:
        cat = category_repo.get_category(conn, owner_id, category_id)
        if not cat:
            raise PermissionError("Category not found or not owned by you.")
        if category_repo.count_products(conn, owner_id, category_id) > 0:
            raise ValueError("Cannot delete a category that has products. Move or delete those products first.")
        category_repo.delete_category(conn, owner_id, category_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
