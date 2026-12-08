"""Advanced analytics engine — derived ONLY from persisted data.

No DB schema change. All metrics are calculated from products,
purchases and sales already in SQLite. Definitions (also in README):

ABC (Pareto, revenue in last `days` days, default 90):
  sort products by revenue desc; cumulative % before a product decides
  its class: <80% -> A, <95% -> B, otherwise C. No sales in period -> C.

Movement:
  Fast  = avg daily demand >= 0.5/day in last 30 days.
  Slow  = sold in last 90 days but avg < 0.1/day in last 30 days, stock > 0.
  Dead  = no sale in last 90 days AND stock > 0.
  capital_tied_up = current_stock * unit_price.

Turnover (default 90 days):
  turnover = sales value in period / current inventory value.
  There are no historical inventory snapshots, so current inventory
  value is used as the average — this is documented, not hidden.
  If inventory value is 0, turnover is None ("—").
  days_of_stock = current_stock / avg daily demand over the period;
  None when demand is 0.

Profitability (ESTIMATED, labelled as such in UI/README):
  Cost basis = latest purchase unit_cost for that product.
  If a product was never purchased, cost = unit_price, gross profit = 0,
  margin = 0, no_cost_data = True. Never presented as accounting profit.

Supplier score: only what the data supports — purchases, units, spent,
avg unit cost, products supplied, last purchase date. No invented
on-time %: delivery dates are not in the schema.
"""
from datetime import date, timedelta

from database import get_connection
from repositories import product_repo, sale_repo
from services import analytics_service, replenishment_service


def _products(db_path, owner_id):
    conn = get_connection(db_path)
    try:
        return product_repo.list_products(conn, owner_id)
    finally:
        conn.close()


def _sales_by_product(db_path, owner_id, days):
    """{product_id: {'qty': int, 'revenue': float}} for sales in last `days` days."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT product_id, COALESCE(SUM(quantity),0) AS qty,
                      COALESCE(SUM(quantity*unit_price),0) AS revenue
               FROM sales WHERE owner_id=? AND sale_date>=date('now',?)
               GROUP BY product_id""",
            (owner_id, f"-{days} days"),
        ).fetchall()
        return {r["product_id"]: {"qty": int(r["qty"]), "revenue": round(float(r["revenue"]), 2)} for r in rows}
    finally:
        conn.close()


def _latest_cost(db_path, owner_id, product_id):
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            """SELECT unit_cost FROM purchases WHERE owner_id=? AND product_id=?
               ORDER BY purchase_date DESC, id DESC LIMIT 1""",
            (owner_id, product_id),
        ).fetchone()
        return float(row["unit_cost"]) if row else None
    finally:
        conn.close()


def abc_classification(db_path, owner_id, days=90):
    """ABC classification by sales revenue (Pareto). Returns rows sorted by revenue desc."""
    products = _products(db_path, owner_id)
    sales = _sales_by_product(db_path, owner_id, days)
    rows = []
    for p in products:
        s = sales.get(p["id"], {"qty": 0, "revenue": 0.0})
        rows.append({
            "product_id": p["id"], "sku": p["sku"], "product_name": p["name"],
            "category": p.get("category_name") or "Uncategorised",
            "current_stock": int(p["current_stock"]), "unit_price": float(p["unit_price"]),
            "qty_sold": s["qty"], "revenue": s["revenue"],
        })
    total = sum(r["revenue"] for r in rows)
    rows.sort(key=lambda r: -r["revenue"])
    cumulative = 0.0
    for r in rows:
        if total <= 0 or r["revenue"] <= 0:
            cls, cum_pct = "C", 100.0 if total <= 0 else round(cumulative / total * 100, 2)
        else:
            cum_before_pct = cumulative / total * 100
            cls = "A" if cum_before_pct < 80 else ("B" if cum_before_pct < 95 else "C")
            cumulative += r["revenue"]
            cum_pct = round(cumulative / total * 100, 2)
        r["abc_class"] = cls
        r["cumulative_pct"] = cum_pct
        r["revenue_share_pct"] = round(r["revenue"] / total * 100, 2) if total > 0 else 0.0
    summary = {
        "A": {"count": sum(1 for r in rows if r["abc_class"] == "A"),
              "revenue": round(sum(r["revenue"] for r in rows if r["abc_class"] == "A"), 2)},
        "B": {"count": sum(1 for r in rows if r["abc_class"] == "B"),
              "revenue": round(sum(r["revenue"] for r in rows if r["abc_class"] == "B"), 2)},
        "C": {"count": sum(1 for r in rows if r["abc_class"] == "C"),
              "revenue": round(sum(r["revenue"] for r in rows if r["abc_class"] == "C"), 2)},
        "total_revenue": round(total, 2),
    }
    return {"rows": rows, "summary": summary, "days": days}


def classify_movement(db_path, owner_id, days_30=30, days_90=90):
    """Fast / Slow / Dead / Normal per product. See module docstring."""
    products = _products(db_path, owner_id)
    sales30 = _sales_by_product(db_path, owner_id, days_30)
    sales90 = _sales_by_product(db_path, owner_id, days_90)
    rows = []
    for p in products:
        qty30 = sales30.get(p["id"], {"qty": 0})["qty"]
        qty90 = sales90.get(p["id"], {"qty": 0})["qty"]
        avg30 = qty30 / days_30 if days_30 else 0.0
        stock = int(p["current_stock"])
        if qty90 == 0 and stock > 0:
            cls = "Dead"
        elif avg30 >= 0.5:
            cls = "Fast"
        elif qty90 > 0 and avg30 < 0.1 and stock > 0:
            cls = "Slow"
        else:
            cls = "Normal"
        rows.append({
            "product_id": p["id"], "sku": p["sku"], "product_name": p["name"],
            "category": p.get("category_name") or "Uncategorised",
            "current_stock": stock, "unit_price": float(p["unit_price"]),
            "capital_tied_up": round(stock * float(p["unit_price"]), 2),
            "qty_sold_30d": qty30, "qty_sold_90d": qty90,
            "avg_daily_demand_30d": round(avg30, 2),
            "movement_class": cls,
        })
    return rows


# Friendly alias — same calculation, clearer name for UI code.
classify_products = classify_movement
movement_classification = classify_movement


def turnover(db_path, owner_id, days=90):
    """Inventory turnover over `days` days + per-product days of stock."""
    products = _products(db_path, owner_id)
    sales = _sales_by_product(db_path, owner_id, days)
    sales_value = round(sum(s["revenue"] for s in sales.values()), 2)
    inventory_value = round(sum(int(p["current_stock"]) * float(p["unit_price"]) for p in products), 2)
    ratio = round(sales_value / inventory_value, 2) if inventory_value > 0 else None
    rows = []
    for p in products:
        qty = sales.get(p["id"], {"qty": 0})["qty"]
        avg = qty / days if days else 0.0
        stock = int(p["current_stock"])
        rows.append({
            "product_id": p["id"], "sku": p["sku"], "product_name": p["name"],
            "current_stock": stock, "unit_price": float(p["unit_price"]),
            "inventory_value": round(stock * float(p["unit_price"]), 2),
            "qty_sold": qty, "revenue": sales.get(p["id"], {"revenue": 0.0})["revenue"],
            "avg_daily_demand": round(avg, 2),
            "days_of_stock": round(stock / avg, 1) if avg > 0 else None,
        })
    rows.sort(key=lambda r: (r["days_of_stock"] is None, r["days_of_stock"] if r["days_of_stock"] is not None else 0))
    return {
        "days": days, "sales_value": sales_value, "inventory_value": inventory_value,
        "turnover_ratio": ratio, "rows": rows,
    }


def profitability(db_path, owner_id, days=90):
    """Estimated gross profit per product. Cost = latest purchase unit_cost."""
    products = _products(db_path, owner_id)
    sales = _sales_by_product(db_path, owner_id, days)
    rows = []
    for p in products:
        s = sales.get(p["id"], {"qty": 0, "revenue": 0.0})
        cost = _latest_cost(db_path, owner_id, p["id"])
        no_cost = cost is None
        if no_cost:
            cost = float(p["unit_price"])
        revenue = float(s["revenue"])
        gross = round(revenue - s["qty"] * cost, 2) if not no_cost else 0.0
        margin = round(gross / revenue * 100, 2) if revenue > 0 and not no_cost else 0.0
        rows.append({
            "product_id": p["id"], "sku": p["sku"], "product_name": p["name"],
            "qty_sold": s["qty"], "revenue": revenue,
            "unit_cost": round(cost, 2), "no_cost_data": no_cost,
            "gross_profit": gross, "margin_pct": margin,
        })
    rows.sort(key=lambda r: -r["gross_profit"])
    return {
        "days": days, "rows": rows,
        "total_revenue": round(sum(r["revenue"] for r in rows), 2),
        "total_gross_profit": round(sum(r["gross_profit"] for r in rows), 2),
    }


def supplier_score(db_path, owner_id):
    """Supplier performance from persisted purchases only. No invented on-time %."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT s.id AS supplier_id, s.name AS supplier,
                      COUNT(pu.id) AS purchases,
                      COALESCE(SUM(pu.quantity),0) AS units,
                      COALESCE(SUM(pu.quantity*pu.unit_cost),0) AS spent,
                      COUNT(DISTINCT pu.product_id) AS products_supplied,
                      MAX(pu.purchase_date) AS last_purchase_date
               FROM suppliers s LEFT JOIN purchases pu
                 ON pu.supplier_id=s.id AND pu.owner_id=s.owner_id
               WHERE s.owner_id=? GROUP BY s.id ORDER BY spent DESC""",
            (owner_id,),
        ).fetchall()
    finally:
        conn.close()
    out = []
    for r in rows:
        units = int(r["units"])
        out.append({
            "supplier_id": r["supplier_id"], "supplier": r["supplier"],
            "purchases": int(r["purchases"]), "units": units,
            "spent": round(float(r["spent"]), 2),
            "avg_unit_cost": round(float(r["spent"]) / units, 2) if units else 0.0,
            "products_supplied": int(r["products_supplied"]),
            "last_purchase_date": r["last_purchase_date"],
        })
    return out


def sales_vs_purchases(db_path, owner_id, days=90):
    """Monthly sales value vs purchase cost over the last `days` days."""
    conn = get_connection(db_path)
    try:
        sales = {r["month"]: round(float(r["value"]), 2) for r in conn.execute(
            """SELECT strftime('%Y-%m', sale_date) AS month,
                      COALESCE(SUM(quantity*unit_price),0) AS value FROM sales
               WHERE owner_id=? AND sale_date>=date('now',?) GROUP BY month""",
            (owner_id, f"-{days} days")).fetchall()}
        purch = {r["month"]: round(float(r["value"]), 2) for r in conn.execute(
            """SELECT strftime('%Y-%m', purchase_date) AS month,
                      COALESCE(SUM(quantity*unit_cost),0) AS value FROM purchases
               WHERE owner_id=? AND purchase_date>=date('now',?) GROUP BY month""",
            (owner_id, f"-{days} days")).fetchall()}
    finally:
        conn.close()
    months = []
    start = date.today() - timedelta(days=days)
    cur = date(start.year, start.month, 1)
    today = date.today()
    while cur <= today:
        months.append(cur.strftime("%Y-%m"))
        cur = date(cur.year + 1, 1, 1) if cur.month == 12 else date(cur.year, cur.month + 1, 1)
    rows = [{"month": m, "sales_value": sales.get(m, 0.0), "purchase_cost": purch.get(m, 0.0),
             "net": round(sales.get(m, 0.0) - purch.get(m, 0.0), 2)} for m in months]
    return {"days": days, "rows": rows,
            "total_sales": round(sum(r["sales_value"] for r in rows), 2),
            "total_purchases": round(sum(r["purchase_cost"] for r in rows), 2)}


def sales_delta(db_path, owner_id, days=30):
    """Sales in the last `days` days vs the previous `days` days (for KPI deltas)."""
    conn = get_connection(db_path)
    try:
        def _sum(start_days, end_days):
            row = conn.execute(
                """SELECT COALESCE(SUM(quantity*unit_price),0) AS v FROM sales
                   WHERE owner_id=? AND sale_date>=date('now',?) AND sale_date<date('now',?)""",
                (owner_id, f"-{start_days} days", f"-{end_days} days")).fetchone()
            return round(float(row["v"]), 2)
        current = _sum(days, 0)
        previous = _sum(days * 2, days)
    finally:
        conn.close()
    delta = round(current - previous, 2)
    pct = round(delta / previous * 100, 1) if previous > 0 else (100.0 if current > 0 else 0.0)
    return {"current": current, "previous": previous, "delta": delta, "delta_pct": pct}


def low_stock_tiers(db_path, owner_id):
    """CRITICAL (stock 0) / LOW (<= min) / WATCH (<= ROP), with days-left. Sorted by urgency."""
    recs = replenishment_service.list_recommendations(db_path, owner_id)
    out = []
    for r in recs:
        avg = r["avg_daily_demand"]
        if r["current_stock"] == 0:
            tier = "CRITICAL"
        elif r["current_stock"] <= r["min_stock"]:
            tier = "LOW"
        elif r["current_stock"] <= r["reorder_point"]:
            tier = "WATCH"
        else:
            tier = "OK"
        days_left = round(r["current_stock"] / avg, 1) if avg and avg > 0 else None
        out.append({**r, "tier": tier, "days_left": days_left})
    order = {"CRITICAL": 0, "LOW": 1, "WATCH": 2, "OK": 3}
    out.sort(key=lambda r: (order[r["tier"]], r["days_left"] if r["days_left"] is not None else 9999))
    return out
