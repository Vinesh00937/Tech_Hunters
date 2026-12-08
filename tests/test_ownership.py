import pytest

from services import category_service, product_service, purchase_service, sale_service, supplier_service


def test_user_b_cannot_list_user_a_products(db_path, setup_a, user_b):
    assert product_service.list_products(db_path, user_b["id"]) == []
    assert category_service.list_categories(db_path, user_b["id"]) == []
    assert supplier_service.list_suppliers(db_path, user_b["id"]) == []


def test_user_b_cannot_get_update_delete_user_a_product(db_path, setup_a, user_b):
    pid = setup_a["product"]["id"]
    with pytest.raises(PermissionError):
        product_service.get_product(db_path, user_b["id"], pid)
    with pytest.raises(PermissionError):
        product_service.update_product(db_path, user_b["id"], pid, name="Hacked")
    with pytest.raises(PermissionError):
        product_service.delete_product(db_path, user_b["id"], pid)
    # Product is unchanged for owner A.
    assert product_service.get_product(db_path, setup_a["user"]["id"], pid)["name"] == "Wireless Mouse"


def test_user_b_cannot_purchase_or_sell_user_a_product(db_path, setup_a, user_b):
    p = setup_a["product"]
    with pytest.raises(PermissionError):
        purchase_service.create_purchase(db_path, user_b["id"], p["id"], setup_a["supplier"]["id"], 5, 100, "2026-12-01")
    with pytest.raises(PermissionError):
        sale_service.create_sale(db_path, user_b["id"], p["id"], 1, 100, "2026-12-01")


def test_user_b_cannot_use_user_a_category(db_path, setup_a, user_b):
    cat_b = category_service.create_category(db_path, user_b["id"], "Stationery")
    with pytest.raises(ValueError):
        product_service.create_product(db_path, user_b["id"], "Pen", "B-001", setup_a["category"]["id"], None, 50, 0, 0, 3)
    # Own category works.
    prod = product_service.create_product(db_path, user_b["id"], "Pen", "B-001", cat_b["id"], None, 50, 0, 0, 3)
    assert prod["owner_id"] == user_b["id"]
