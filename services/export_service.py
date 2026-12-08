"""Owner-filtered CSV exports. Every builder reads only the requesting
user's (owner_id) records, via the existing services / analytics engine.
Returns CSV bytes (UTF-8) ready for st.download_button.
"""
import pandas as pd

from services import (analytics_engine, analytics_service, product_service,
                      purchase_service, sale_service)
from utils.security import sanitise_csv_value


def _to_csv(rows, columns):
    # Sanitise every cell first: a product / supplier name starting with
    # "=" could otherwise run as an Excel formula when the CSV is opened.
    safe_rows = [{k: sanitise_csv_value(v) for k, v in r.items()} for r in rows]
    df = pd.DataFrame(safe_rows, columns=columns)
    return df.to_csv(index=False).encode("utf-8")


def inventory_csv(db_path, owner_id):
    products = product_service.list_products(db_path, owner_id)
    rows = [{**p, "value": round(p["current_stock"] * p["unit_price"], 2)} for p in products]
    return _to_csv(rows, ["sku", "name", "category_name", "supplier_name", "unit_price",
                          "current_stock", "min_stock", "lead_time_days", "value"])


def sales_csv(db_path, owner_id, start=None, end=None):
    sales = sale_service.list_sales(db_path, owner_id)
    if start:
        sales = [s for s in sales if str(start) <= s["sale_date"] <= str(end or "9999-12-31")]
    rows = [{**s, "total": round(s["quantity"] * s["unit_price"], 2)} for s in sales]
    return _to_csv(rows, ["sale_date", "product_name", "sku", "quantity", "unit_price", "total", "reference"])


def purchases_csv(db_path, owner_id, start=None, end=None):
    purch = purchase_service.list_purchases(db_path, owner_id)
    if start:
        purch = [p for p in purch if str(start) <= p["purchase_date"] <= str(end or "9999-12-31")]
    rows = [{**p, "total_cost": round(p["quantity"] * p["unit_cost"], 2)} for p in purch]
    return _to_csv(rows, ["purchase_date", "product_name", "sku", "supplier_name", "quantity", "unit_cost", "total_cost"])


def abc_csv(db_path, owner_id, days=90):
    return _to_csv(analytics_engine.abc_classification(db_path, owner_id, days)["rows"],
                   ["abc_class", "product_name", "sku", "category", "qty_sold", "revenue",
                    "revenue_share_pct", "cumulative_pct"])


def dead_stock_csv(db_path, owner_id):
    dead = [r for r in analytics_engine.classify_movement(db_path, owner_id)
            if r["movement_class"] == "Dead"]
    return _to_csv(dead, ["product_name", "sku", "category", "current_stock", "unit_price", "capital_tied_up"])


def profitability_csv(db_path, owner_id, days=90):
    return _to_csv(analytics_engine.profitability(db_path, owner_id, days)["rows"],
                   ["product_name", "sku", "qty_sold", "revenue", "unit_cost",
                    "gross_profit", "margin_pct", "no_cost_data"])
