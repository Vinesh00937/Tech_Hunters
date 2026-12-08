"""QA audit tests: forced mid-transaction failure must roll back fully.

Added during the independent audit 2026-12-08. The existing suite only
tested validation failures (which happen before any write). These tests
simulate a crash AFTER the purchase/sale row is inserted, by making
movement creation raise, and verify no partial record remains.
"""
from repositories import movement_repo
from services import product_service, purchase_service, sale_service, stock_service


def _boom(*args, **kwargs):
    raise RuntimeError("simulated crash after insert")


def test_forced_failure_purchase_rolls_back(db_path, setup_a, monkeypatch):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    before = product_service.get_product(db_path, uid, p["id"])["current_stock"]
    monkeypatch.setattr(movement_repo, "create_movement", _boom)
    try:
        purchase_service.create_purchase(db_path, uid, p["id"], setup_a["supplier"]["id"], 7, 1800, "2026-12-01")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
    assert product_service.get_product(db_path, uid, p["id"])["current_stock"] == before
    assert purchase_service.list_purchases(db_path, uid) == []
    assert stock_service.recompute_stock(db_path, uid, p["id"]) == before


def test_forced_failure_sale_rolls_back(db_path, setup_a, monkeypatch):
    uid = setup_a["user"]["id"]
    p = setup_a["product"]
    before = product_service.get_product(db_path, uid, p["id"])["current_stock"]
    monkeypatch.setattr(movement_repo, "create_movement", _boom)
    try:
        sale_service.create_sale(db_path, uid, p["id"], 2, 2500, "2026-12-02")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
    assert product_service.get_product(db_path, uid, p["id"])["current_stock"] == before
    assert sale_service.list_sales(db_path, uid) == []
    assert stock_service.recompute_stock(db_path, uid, p["id"]) == before
