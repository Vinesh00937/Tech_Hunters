"""End-to-end: product -> purchase -> sale -> verify stock + history + analytics."""
from datetime import date

from services import (analytics_service, category_service, product_service,
                      purchase_service, replenishment_service, sale_service,
                      stock_service, supplier_service)


def test_full_inventory_flow(db_path, user_a):
    uid = user_a["id"]
    today = date.today().isoformat()
    cat = category_service.create_category(db_path, uid, "Grocery")
    sup = supplier_service.create_supplier(db_path, uid, "Fresh Foods")
    prod = product_service.create_product(db_path, uid, "Rice 1kg", "INT-001", cat["id"], sup["id"], 450, 10, 5, 5)
    assert prod["current_stock"] == 10

    purchase_service.create_purchase(db_path, uid, prod["id"], sup["id"], 20, 380, today)
    assert product_service.get_product(db_path, uid, prod["id"])["current_stock"] == 30

    sale_service.create_sale(db_path, uid, prod["id"], 12, 450, today, "INV-900")
    final = product_service.get_product(db_path, uid, prod["id"])
    assert final["current_stock"] == 18
    assert stock_service.recompute_stock(db_path, uid, prod["id"]) == 18

    movements = stock_service.list_movements(db_path, uid, prod["id"])
    types = [m["movement_type"] for m in movements]
    assert "OPENING" in types and "PURCHASE" in types and "SALE" in types

    summary = analytics_service.dashboard_summary(db_path, uid)
    assert summary["total_products"] == 1
    assert summary["inventory_value"] == 18 * 450
    assert summary["sales_last_30d_value"] == 12 * 450

    rec = replenishment_service.calculate_rop(db_path, uid, prod["id"])
    assert rec["avg_daily_demand"] == round(12 / 30, 2)
    assert rec["status"] == "OK"
