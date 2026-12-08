import pytest

from services import category_service, product_service


def test_create_product_ok(db_path, setup_a):
    assert setup_a["product"]["current_stock"] == 20
    assert setup_a["product"]["sku"] == "TST-001"


def test_duplicate_sku_rejected(db_path, setup_a):
    uid = setup_a["user"]["id"]
    with pytest.raises(ValueError, match="SKU already exists"):
        product_service.create_product(db_path, uid, "Other Mouse", "TST-001", setup_a["category"]["id"], setup_a["supplier"]["id"], 100, 0, 0, 3)


def test_negative_price_rejected(db_path, setup_a):
    uid = setup_a["user"]["id"]
    with pytest.raises(ValueError, match="cannot be negative"):
        product_service.create_product(db_path, uid, "Bad", "TST-002", setup_a["category"]["id"], None, -5, 0, 0, 3)


def test_negative_stock_rejected(db_path, setup_a):
    uid = setup_a["user"]["id"]
    with pytest.raises(ValueError):
        product_service.create_product(db_path, uid, "Bad", "TST-003", setup_a["category"]["id"], None, 100, -1, 0, 3)


def test_invalid_category_rejected(db_path, setup_a):
    uid = setup_a["user"]["id"]
    with pytest.raises(ValueError):
        product_service.create_product(db_path, uid, "Bad", "TST-004", 99999, None, 100, 0, 0, 3)


def test_update_and_delete_product(db_path, setup_a):
    uid = setup_a["user"]["id"]
    pid = setup_a["product"]["id"]
    updated = product_service.update_product(db_path, uid, pid, unit_price=3000, min_stock=8)
    assert updated["unit_price"] == 3000 and updated["min_stock"] == 8
    product_service.delete_product(db_path, uid, pid)
    assert product_service.list_products(db_path, uid) == []


def test_delete_category_in_use_blocked(db_path, setup_a):
    with pytest.raises(ValueError, match="has products"):
        category_service.delete_category(db_path, setup_a["user"]["id"], setup_a["category"]["id"])

def test_negative_lead_time_rejected(db_path, setup_a):
    """FR-09 / NFR-04: invalid (negative) lead time is rejected, not stored."""
    uid = setup_a["user"]["id"]
    with pytest.raises(ValueError):
        product_service.create_product(db_path, uid, "Bad Lead", "SKU-LEAD-1", setup_a["category"]["id"], setup_a["supplier"]["id"], 100, 10, 5, -1)
