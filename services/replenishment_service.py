"""Reorder Point (FR-09), documented formula:
ROP = (Average Daily Demand x Lead Time) + Safety Stock
Safety Stock = Average Daily Demand x 2 days.
Fallback when no sales in the last 30 days: ROP = min_stock_threshold.
Suggested order qty = max(ROP*2 - current_stock, 0).
"""
import math

from database import get_connection
from repositories import product_repo, sale_repo, supplier_repo


def calculate_rop(db_path, owner_id, product_id, days=30):
    conn = get_connection(db_path)
    try:
        product = product_repo.get_product(conn, owner_id, product_id)
        if not product:
            raise PermissionError("Product not found or not owned by you.")
        total_sold = sale_repo.total_sold_last_days(conn, owner_id, product_id, days)
        lead = int(product["lead_time_days"])
        current = int(product["current_stock"])
        min_stock = int(product["min_stock"])
        if total_sold <= 0:
            avg = 0.0
            safety = 0.0
            rop = float(min_stock)
            method = "fallback: no demand history in last 30 days, ROP = min_stock"
        else:
            avg = total_sold / days
            safety = avg * 2
            rop = avg * lead + safety
            method = "ROP = avg_daily_demand x lead_time + safety_stock (avg x 2 days)"
        rop_int = int(math.ceil(rop))
        suggested = max(rop_int * 2 - current, 0)
        if current <= min_stock:
            status = "LOW"
        elif current <= rop_int:
            status = "REORDER"
        else:
            status = "OK"
        supplier = supplier_repo.get_supplier(conn, owner_id, product["supplier_id"]) if product.get("supplier_id") else None
        return {
            "product_id": product_id,
            "product_name": product["name"],
            "sku": product["sku"],
            "current_stock": current,
            "min_stock": min_stock,
            "lead_time_days": lead,
            "avg_daily_demand": round(avg, 2),
            "safety_stock": round(safety, 2),
            "reorder_point": rop_int,
            "suggested_qty": suggested,
            "status": status,
            "method": method,
            "supplier_id": product.get("supplier_id"),
            "supplier_name": supplier["name"] if supplier else None,
        }
    finally:
        conn.close()


def list_recommendations(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        products = product_repo.list_products(conn, owner_id)
    finally:
        conn.close()
    recs = [calculate_rop(db_path, owner_id, p["id"]) for p in products]
    recs.sort(key=lambda r: (0 if r["status"] == "LOW" else 1 if r["status"] == "REORDER" else 2, r["current_stock"]))
    return recs
