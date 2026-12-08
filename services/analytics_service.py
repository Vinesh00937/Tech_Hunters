"""Analytics derived only from persisted data (FR-10)."""
from datetime import date, timedelta

from database import get_connection
from repositories import product_repo


def _conn(db_path):
    return get_connection(db_path)


def dashboard_summary(db_path, owner_id):
    conn = _conn(db_path)
    try:
        products = product_repo.list_products(conn, owner_id)
        total_value = sum(p["current_stock"] * p["unit_price"] for p in products)
        low = [p for p in products if p["current_stock"] <= p["min_stock"]]
        today = date.today().isoformat()
        row = conn.execute(
            "SELECT COALESCE(SUM(quantity*unit_price),0) AS v, COALESCE(SUM(quantity),0) AS q FROM sales WHERE owner_id=? AND sale_date=?",
            (owner_id, today),
        ).fetchone()
        row30 = conn.execute(
            "SELECT COALESCE(SUM(quantity*unit_price),0) AS v FROM sales WHERE owner_id=? AND sale_date>=date('now','-30 days')",
            (owner_id,),
        ).fetchone()
        return {
            "total_products": len(products),
            "total_stock_units": sum(p["current_stock"] for p in products),
            "inventory_value": round(total_value, 2),
            "low_stock_count": len(low),
            "today_sales_value": round(float(row["v"]), 2),
            "today_sales_qty": int(row["q"]),
            "sales_last_30d_value": round(float(row30["v"]), 2),
        }
    finally:
        conn.close()


def sales_trend(db_path, owner_id, days=30):
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            """SELECT sale_date AS date, COALESCE(SUM(quantity*unit_price),0) AS value,
                      COALESCE(SUM(quantity),0) AS qty FROM sales
               WHERE owner_id=? AND sale_date>=date('now',?) GROUP BY sale_date ORDER BY sale_date""",
            (owner_id, f"-{days} days"),
        ).fetchall()
        # Fill missing days with 0 so the chart is continuous.
        result, by_date = [], {r["date"]: {"date": r["date"], "value": round(float(r["value"]), 2), "qty": int(r["qty"])} for r in rows}
        for i in range(days, -1, -1):
            d = (date.today() - timedelta(days=i)).isoformat()
            result.append(by_date.get(d, {"date": d, "value": 0.0, "qty": 0}))
        return result
    finally:
        conn.close()


def top_sellers(db_path, owner_id, limit=5, days=30):
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            """SELECT p.name AS product_name, p.sku AS sku, COALESCE(SUM(s.quantity),0) AS qty,
                      COALESCE(SUM(s.quantity*s.unit_price),0) AS revenue
               FROM sales s JOIN products p ON s.product_id=p.id
               WHERE s.owner_id=? AND s.sale_date>=date('now',?)
               GROUP BY p.id ORDER BY qty DESC LIMIT ?""",
            (owner_id, f"-{days} days", limit),
        ).fetchall()
        return [dict(r, revenue=round(float(r["revenue"]), 2), qty=int(r["qty"])) for r in rows]
    finally:
        conn.close()


def slow_movers(db_path, owner_id, days=30):
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            """SELECT p.* FROM products p WHERE p.owner_id=? AND p.current_stock>0 AND p.id NOT IN
               (SELECT product_id FROM sales WHERE owner_id=? AND sale_date>=date('now',?))
               ORDER BY p.current_stock DESC""",
            (owner_id, owner_id, f"-{days} days"),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def inventory_valuation(db_path, owner_id):
    conn = _conn(db_path)
    try:
        products = product_repo.list_products(conn, owner_id)
        total = sum(p["current_stock"] * p["unit_price"] for p in products)
        by_cat = {}
        for p in products:
            cat = p.get("category_name") or "Uncategorised"
            by_cat[cat] = by_cat.get(cat, 0.0) + p["current_stock"] * p["unit_price"]
        return {
            "total_value": round(total, 2),
            "by_category": [{"category": k, "value": round(v, 2)} for k, v in sorted(by_cat.items(), key=lambda x: -x[1])],
            "products": [{**p, "value": round(p["current_stock"] * p["unit_price"], 2)} for p in products],
        }
    finally:
        conn.close()


def supplier_performance(db_path, owner_id):
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            """SELECT s.name AS supplier, COUNT(pu.id) AS purchases, COALESCE(SUM(pu.quantity),0) AS units,
                      COALESCE(SUM(pu.quantity*pu.unit_cost),0) AS spent
               FROM suppliers s LEFT JOIN purchases pu ON pu.supplier_id=s.id AND pu.owner_id=s.owner_id
               WHERE s.owner_id=? GROUP BY s.id ORDER BY spent DESC""",
            (owner_id,),
        ).fetchall()
        return [dict(r, units=int(r["units"]), purchases=int(r["purchases"]), spent=round(float(r["spent"]), 2)) for r in rows]
    finally:
        conn.close()


def sales_by_category(db_path, owner_id, days=30):
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            """SELECT c.name AS category, COALESCE(SUM(s.quantity*s.unit_price),0) AS revenue,
                      COALESCE(SUM(s.quantity),0) AS qty
               FROM sales s JOIN products p ON s.product_id=p.id JOIN categories c ON p.category_id=c.id
               WHERE s.owner_id=? AND s.sale_date>=date('now',?) GROUP BY c.id ORDER BY revenue DESC""",
            (owner_id, f"-{days} days"),
        ).fetchall()
        return [dict(r, revenue=round(float(r["revenue"]), 2), qty=int(r["qty"])) for r in rows]
    finally:
        conn.close()
