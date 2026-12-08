from datetime import date, timedelta

from services import replenishment_service, sale_service


def _today(days_ago=0):
    return (date.today() - timedelta(days=days_ago)).isoformat()


def test_rop_normal(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]  # stock 20, lead 3
    # 30 sold in last 30 days -> avg 1/day, safety 2, ROP = 1*3+2 = 5
    sale_service.create_sale(db_path, uid, p["id"], 15, 2500, _today(2))
    # need 15 more sold but stock is now 5; buy first
    from services import purchase_service
    purchase_service.create_purchase(db_path, uid, p["id"], setup_a["supplier"]["id"], 30, 1800, _today(1))
    sale_service.create_sale(db_path, uid, p["id"], 15, 2500, _today(1))
    rec = replenishment_service.calculate_rop(db_path, uid, p["id"])
    assert rec["avg_daily_demand"] == 1.0
    assert rec["safety_stock"] == 2.0
    assert rec["reorder_point"] == 5
    assert rec["current_stock"] == 20
    assert rec["status"] == "OK"


def test_rop_zero_lead_time(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    from services import product_service, purchase_service
    product_service.update_product(db_path, uid, p["id"], lead_time_days=0)
    purchase_service.create_purchase(db_path, uid, p["id"], setup_a["supplier"]["id"], 30, 1800, _today(1))
    sale_service.create_sale(db_path, uid, p["id"], 30, 2500, _today(1))
    rec = replenishment_service.calculate_rop(db_path, uid, p["id"])
    # avg 1/day, lead 0, safety 2 -> ROP 2
    assert rec["reorder_point"] == 2


def test_rop_no_history_fallback_to_min_stock(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]  # min_stock 5, no sales
    rec = replenishment_service.calculate_rop(db_path, uid, p["id"])
    assert rec["avg_daily_demand"] == 0.0
    assert rec["reorder_point"] == 5
    assert "fallback" in rec["method"]
    assert rec["suggested_qty"] == 0  # stock 20 > ROP*2=10


def test_rop_suggested_qty_when_low(db_path, setup_a):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    sale_service.create_sale(db_path, uid, p["id"], 18, 2500, _today(1))
    rec = replenishment_service.calculate_rop(db_path, uid, p["id"])
    assert rec["status"] == "LOW"  # stock 2 <= min 5
    assert rec["suggested_qty"] > 0
