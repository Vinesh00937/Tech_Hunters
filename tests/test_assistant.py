"""Upgrade tests: rule-based assistant — correct numbers, safe fallback, cross-user isolation."""
from datetime import date, timedelta

from services import assistant_service, category_service, product_service, purchase_service, sale_service, supplier_service


def _d(days_ago):
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _setup(db_path, user):
    uid = user["id"]
    cat = category_service.create_category(db_path, uid, "Grocery")
    sup = supplier_service.create_supplier(db_path, uid, "Sup")
    p = product_service.create_product(db_path, uid, "Rice", "AST-1", cat["id"], sup["id"], 500, 5, 10, 3)
    purchase_service.create_purchase(db_path, uid, p["id"], sup["id"], 20, 400, _d(5))
    sale_service.create_sale(db_path, uid, p["id"], 15, 500, _d(2))
    return p


def test_assistant_low_stock_and_reorder(db_path, user_a):
    _setup(db_path, user_a)
    r = assistant_service.answer(db_path, user_a["id"], "What is low in stock?")
    assert r["intent"] == "low_stock" and "Rice" in r["answer_text"]
    assert any(row.get("product_name") == "Rice" for row in r["table_rows"])
    r2 = assistant_service.answer(db_path, user_a["id"], "What should I reorder?")
    assert r2["intent"] == "reorder" and "Rice" in r2["answer_text"]


def test_assistant_top_sellers_valuation_turnover(db_path, user_a):
    _setup(db_path, user_a)
    top = assistant_service.answer(db_path, user_a["id"], "Who are my top sellers?")
    assert top["intent"] == "top_sellers" and top["table_rows"][0]["product_name"] == "Rice"
    val = assistant_service.answer(db_path, user_a["id"], "What is my inventory worth?")
    # stock 5+20-15=10 x 500 = 5000
    assert val["intent"] == "valuation" and "5,000" in val["answer_text"]
    turn = assistant_service.answer(db_path, user_a["id"], "What is my inventory turnover?")
    assert turn["intent"] == "turnover" and turn["table_rows"]


def test_assistant_profitability_and_product_lookup(db_path, user_a):
    _setup(db_path, user_a)
    prof = assistant_service.answer(db_path, user_a["id"], "What is my most profitable product?")
    assert prof["intent"] == "profitability"
    assert prof["table_rows"][0]["gross_profit"] == 15 * 500 - 15 * 400
    look = assistant_service.answer(db_path, user_a["id"], "Tell me about AST-1")
    assert look["intent"] == "product_lookup" and "Rice" in look["answer_text"]


def test_assistant_unknown_fallback_invents_nothing(db_path, user_a):
    _setup(db_path, user_a)
    r = assistant_service.answer(db_path, user_a["id"], "Will it rain tomorrow and what is the stock market doing?")
    assert r["intent"] == "unknown"
    assert "do not guess" in r["answer_text"].lower() or "only answer from your inventory" in r["answer_text"].lower()
    assert any("low in stock" in row["suggested_question"].lower() for row in r["table_rows"])


def test_assistant_cross_user_only_own_data(db_path, user_a, user_b):
    _setup(db_path, user_a)
    r = assistant_service.answer(db_path, user_b["id"], "What is low in stock?")
    assert r["intent"] == "low_stock" and "Rice" not in r["answer_text"]
    assert r["table_rows"] == []
    r2 = assistant_service.answer(db_path, user_b["id"], "Tell me about AST-1")
    assert r2["intent"] == "unknown"  # B has no such product; must not leak A's
