"""Upgrade tests: ABC, movement classes, turnover, profitability, supplier score, sales vs purchases, low-stock tiers."""
from datetime import date, timedelta

import pytest

from services import (analytics_engine, category_service, product_service,
                      purchase_service, sale_service, supplier_service)


def _d(days_ago):
    return (date.today() - timedelta(days=days_ago)).isoformat()


@pytest.fixture()
def rich(db_path, user_a):
    """A: revenue 80/15/5 products + one never-sold product + one dead product."""
    uid = user_a["id"]
    cat = category_service.create_category(db_path, uid, "Grocery")
    sup = supplier_service.create_supplier(db_path, uid, "Sup")
    def mk(name, sku, price, stock, min_stock=5):
        return product_service.create_product(db_path, uid, name, sku, cat["id"], sup["id"], price, stock, min_stock, 3)
    # Revenue: A-prod 80x100=8000, B-prod 15x100=1500, C-prod 5x100=500 -> total 10000 (80/15/5)
    pa = mk("A Prod", "ABC-A", 100, 50)
    pb = mk("B Prod", "ABC-B", 100, 50)
    pc = mk("C Prod", "ABC-C", 100, 50)
    pd_ = mk("Never Sold", "ABC-N", 100, 10)
    pe = mk("Dead Prod", "ABC-D", 200, 8)  # sold 100 days ago only -> dead in 90d window
    for prod, qty in ((pa, 80), (pb, 15), (pc, 5)):
        purchase_service.create_purchase(db_path, uid, prod["id"], sup["id"], 100, 60, _d(10))
        sale_service.create_sale(db_path, uid, prod["id"], qty, 100, _d(2))
    # Dead: a sale 100 days ago (outside 90d), stock remains
    purchase_service.create_purchase(db_path, uid, pe["id"], sup["id"], 10, 120, _d(100))
    sale_service.create_sale(db_path, uid, pe["id"], 2, 200, _d(100))
    return {"user": user_a, "products": {"a": pa, "b": pb, "c": pc, "n": pd_, "d": pe}, "supplier": sup}


def test_abc_boundary_80_15_5(db_path, rich):
    abc = analytics_engine.abc_classification(db_path, rich["user"]["id"], 90)
    by_sku = {r["sku"]: r["abc_class"] for r in abc["rows"]}
    assert by_sku == {"ABC-A": "A", "ABC-B": "B", "ABC-C": "C", "ABC-N": "C", "ABC-D": "C"}
    assert abc["summary"]["total_revenue"] == 10000
    assert abc["summary"]["A"]["revenue"] == 8000


def test_movement_fast_slow_dead(db_path, rich):
    rows = {r["sku"]: r for r in analytics_engine.classify_movement(db_path, rich["user"]["id"])}
    # A: 80 sold in 30d -> avg 2.67/day -> Fast. C: 5/30=0.17 -> Normal (not slow, avg>=0.1).
    assert rows["ABC-A"]["movement_class"] == "Fast"
    assert rows["ABC-D"]["movement_class"] == "Dead"
    assert rows["ABC-D"]["capital_tied_up"] == 16 * 200  # stock 8 opening +10 purchase -2 sale (100d ago) = 16
    assert rows["ABC-N"]["movement_class"] == "Dead"  # never sold, stock > 0


def test_slow_mover_definition(db_path, user_a):
    uid = user_a["id"]
    cat = category_service.create_category(db_path, uid, "Cat")
    sup = supplier_service.create_supplier(db_path, uid, "Sup")
    p = product_service.create_product(db_path, uid, "Slow", "SLW-1", cat["id"], sup["id"], 100, 20, 5, 3)
    purchase_service.create_purchase(db_path, uid, p["id"], sup["id"], 10, 60, _d(40))
    sale_service.create_sale(db_path, uid, p["id"], 2, 100, _d(40))  # sold in 90d, 0 in 30d -> avg 0 < 0.1
    rows = {r["sku"]: r for r in analytics_engine.classify_movement(db_path, uid)}
    assert rows["SLW-1"]["movement_class"] == "Slow"


def test_turnover_and_days_of_stock(db_path, rich):
    t = analytics_engine.turnover(db_path, rich["user"]["id"], 90)
    assert t["sales_value"] == 10000  # dead product's sale (100d ago) is outside the 90d window
    assert t["inventory_value"] > 0
    assert t["turnover_ratio"] == round(10000 / t["inventory_value"], 2)
    a = [r for r in t["rows"] if r["sku"] == "ABC-A"][0]
    assert a["days_of_stock"] == round(a["current_stock"] / (80 / 90), 1)
    n = [r for r in t["rows"] if r["sku"] == "ABC-N"][0]
    assert n["days_of_stock"] is None  # zero demand


def test_turnover_zero_inventory(db_path, user_a):
    t = analytics_engine.turnover(db_path, user_a["id"], 90)
    assert t["sales_value"] == 0 and t["inventory_value"] == 0 and t["turnover_ratio"] is None


def test_profitability_with_and_without_cost(db_path, rich):
    prof = analytics_engine.profitability(db_path, rich["user"]["id"], 90)
    by_sku = {r["sku"]: r for r in prof["rows"]}
    a = by_sku["ABC-A"]
    assert a["revenue"] == 8000 and a["unit_cost"] == 60
    assert a["gross_profit"] == 8000 - 80 * 60 and a["margin_pct"] == round((8000 - 4800) / 8000 * 100, 2)
    assert a["no_cost_data"] is False
    n = by_sku["ABC-N"]
    assert n["no_cost_data"] is True and n["gross_profit"] == 0 and n["margin_pct"] == 0


def test_supplier_score_no_invented_fields(db_path, rich):
    rows = analytics_engine.supplier_score(db_path, rich["user"]["id"])
    assert len(rows) == 1
    s = rows[0]
    assert s["supplier"] == "Sup" and s["purchases"] == 4 and s["units"] == 310  # 100x3 + 10
    assert "on_time" not in s and "on-time" not in str(s)
    assert s["products_supplied"] == 4 and s["last_purchase_date"] == _d(10)


def test_sales_vs_purchases_monthly(db_path, rich):
    comp = analytics_engine.sales_vs_purchases(db_path, rich["user"]["id"], 90)
    assert comp["total_sales"] == 10000
    assert comp["total_purchases"] == 100 * 60 * 3  # dead product's purchase (100d ago) is outside 90d
    assert comp["rows"] and all("sales_value" in r and "purchase_cost" in r and "net" in r for r in comp["rows"])


def test_low_stock_tiers(db_path, user_a):
    uid = user_a["id"]
    cat = category_service.create_category(db_path, uid, "Cat")
    sup = supplier_service.create_supplier(db_path, uid, "Sup")
    zero = product_service.create_product(db_path, uid, "Zero", "T-0", cat["id"], sup["id"], 100, 0, 5, 3)
    low = product_service.create_product(db_path, uid, "Low", "T-L", cat["id"], sup["id"], 100, 5, 5, 3)
    ok = product_service.create_product(db_path, uid, "Ok", "T-O", cat["id"], sup["id"], 100, 50, 5, 3)
    tiers = {t["sku"]: t for t in analytics_engine.low_stock_tiers(db_path, uid)}
    assert tiers["T-0"]["tier"] == "CRITICAL"
    assert tiers["T-L"]["tier"] == "LOW"
    assert tiers["T-O"]["tier"] == "OK"
    assert tiers["T-0"]["days_left"] is None  # no demand history


def test_sales_delta(db_path, rich):
    d = analytics_engine.sales_delta(db_path, rich["user"]["id"], 30)
    assert d["current"] == 10000 and d["previous"] == 0 and d["delta"] == 10000
