import pytest

from services import product_service, purchase_service, sale_service, stock_service


def test_purchase_increases_stock_and_records_movement(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    purchase_service.create_purchase(db_path, uid, p["id"], setup_a["supplier"]["id"], 10, 1800, "2026-12-01")
    after = product_service.get_product(db_path, uid, p["id"])
    assert after["current_stock"] == 30
    movements = stock_service.list_movements(db_path, uid, p["id"])
    assert any(m["movement_type"] == "PURCHASE" and m["quantity_change"] == 10 and m["stock_after"] == 30 for m in movements)


def test_sale_decreases_stock(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    sale_service.create_sale(db_path, uid, p["id"], 5, 2500, "2026-12-02", "INV-1")
    after = product_service.get_product(db_path, uid, p["id"])
    assert after["current_stock"] == 15
    assert stock_service.recompute_stock(db_path, uid, p["id"]) == 15


def test_insufficient_stock_rejected_and_no_partial_update(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    before = product_service.get_product(db_path, uid, p["id"])["current_stock"]
    with pytest.raises(ValueError, match="Insufficient stock"):
        sale_service.create_sale(db_path, uid, p["id"], 999, 2500, "2026-12-02")
    after = product_service.get_product(db_path, uid, p["id"])
    assert after["current_stock"] == before
    assert sale_service.list_sales(db_path, uid) == []
    assert stock_service.recompute_stock(db_path, uid, p["id"]) == before


def test_invalid_purchase_rolls_back(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    before = product_service.get_product(db_path, uid, p["id"])["current_stock"]
    with pytest.raises(ValueError):
        purchase_service.create_purchase(db_path, uid, p["id"], 99999, 10, 1800, "2026-12-01")
    assert product_service.get_product(db_path, uid, p["id"])["current_stock"] == before
    assert purchase_service.list_purchases(db_path, uid) == []


def test_zero_quantity_rejected(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    with pytest.raises(ValueError):
        purchase_service.create_purchase(db_path, uid, p["id"], setup_a["supplier"]["id"], 0, 1800, "2026-12-01")
    with pytest.raises(ValueError):
        sale_service.create_sale(db_path, uid, p["id"], 0, 2500, "2026-12-02")


@pytest.mark.parametrize("opening,min_stock,expected_low", [(10, 5, False), (5, 5, True), (3, 5, True)])
def test_low_stock_boundaries(db_path, user_a, opening, min_stock, expected_low):
    from services import category_service, supplier_service
    uid = user_a["id"]
    cat = category_service.create_category(db_path, uid, f"Cat-{opening}-{min_stock}")
    sup = supplier_service.create_supplier(db_path, uid, "Sup")
    prod = product_service.create_product(db_path, uid, "Item", f"SKU-{opening}-{min_stock}", cat["id"], sup["id"], 100, opening, min_stock, 3)
    assert stock_service.is_low_stock(prod) is expected_low

def test_movements_date_filter(db_path, setup_a):
    """Reports filter: movements inside the period are shown, outside are not."""
    uid = setup_a["user"]["id"]
    prod = setup_a["product"]
    purchase_service.create_purchase(db_path, uid, prod["id"], setup_a["supplier"]["id"], 10, 1800, "2026-12-01")
    import datetime as _dt
    today = _dt.date.today().isoformat()
    inside = stock_service.list_movements(db_path, uid, prod["id"], start=today, end=today)
    assert any(m["movement_type"] == "PURCHASE" for m in inside)
    outside = stock_service.list_movements(db_path, uid, prod["id"], start="2000-01-01", end="2000-01-31")
    assert outside == []
