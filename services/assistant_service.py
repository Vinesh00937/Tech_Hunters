"""Smart Assistant — RULE-BASED helper only. No ML, no external API, no new dependency.

Deterministic keyword matching over the user's own persisted SQLite data
(via analytics_engine / existing services). Every answer cites its source
numbers. Unknown questions get a safe fallback with suggested questions —
numbers are never invented. Only the requesting user's (owner_id) data
is ever read.
"""
from services import analytics_engine, analytics_service, product_service, replenishment_service

SUGGESTED_QUESTIONS = [
    "What is low in stock?",
    "What should I reorder?",
    "Who are my top sellers?",
    "What is dead stock?",
    "What is my inventory worth?",
    "How is my supplier performance?",
    "What is my most profitable product?",
    "What is my inventory turnover?",
]


def _rows_to_table(rows, columns):
    return [{c: r.get(c) for c in columns} for r in rows]


def answer(db_path, owner_id, question):
    q = (question or "").strip().lower()
    if not q:
        return {"intent": "help", "answer_text": _help_text(),
                "table_rows": [], "source": "No question asked."}

    # Product lookup first: exact SKU or product-name substring.
    products = product_service.list_products(db_path, owner_id)
    for p in products:
        if p["sku"].lower() == q or p["sku"].lower() in q or p["name"].lower() in q:
            rec = replenishment_service.calculate_rop(db_path, owner_id, p["id"])
            cls = [r for r in analytics_engine.classify_movement(db_path, owner_id)
                   if r["product_id"] == p["id"]]
            movement = cls[0]["movement_class"] if cls else "—"
            return {
                "intent": "product_lookup",
                "answer_text": (f"{p['name']} ({p['sku']}): stock {p['current_stock']}, "
                                f"min {p['min_stock']}, price Rs. {p['unit_price']:,.0f}, "
                                f"movement {movement}, reorder point {rec['reorder_point']}, "
                                f"suggested order {rec['suggested_qty']} units."),
                "table_rows": [{"sku": p["sku"], "product": p["name"], "stock": p["current_stock"],
                                "min_stock": p["min_stock"], "price": p["unit_price"],
                                "movement": movement, "reorder_point": rec["reorder_point"],
                                "suggested_qty": rec["suggested_qty"]}],
                "source": "products table + reorder-point calculation (30-day demand).",
            }

    if any(k in q for k in ("low stock", "low-stock", "low in stock", "running out", "out of stock")):
        tiers = [t for t in analytics_engine.low_stock_tiers(db_path, owner_id) if t["tier"] != "OK"]
        if not tiers:
            return {"intent": "low_stock", "answer_text": "No products are low in stock right now.",
                    "table_rows": [], "source": "low-stock tiers (stock vs min stock / ROP)."}
        return {"intent": "low_stock",
                "answer_text": f"{len(tiers)} product(s) need attention: " +
                               ", ".join(f"{t['product_name']} ({t['tier']}, stock {t['current_stock']})" for t in tiers[:5]) + ".",
                "table_rows": _rows_to_table(tiers, ["tier", "product_name", "sku", "current_stock", "min_stock", "reorder_point", "days_left", "suggested_qty"]),
                "source": "low-stock tiers (CRITICAL stock 0, LOW <= min, WATCH <= ROP)."}

    if "reorder" in q or "order" in q:
        recs = [r for r in replenishment_service.list_recommendations(db_path, owner_id) if r["status"] in ("LOW", "REORDER")]
        if not recs:
            return {"intent": "reorder", "answer_text": "No reorders needed right now.",
                    "table_rows": [], "source": "reorder-point calculation."}
        return {"intent": "reorder",
                "answer_text": f"{len(recs)} product(s) to reorder: " +
                               ", ".join(f"{r['product_name']} — order {r['suggested_qty']}" for r in recs[:5]) + ".",
                "table_rows": _rows_to_table(recs, ["product_name", "sku", "current_stock", "reorder_point", "suggested_qty", "supplier_name"]),
                "source": "ROP = avg daily demand x lead time + safety stock (avg x 2 days)."}

    if any(k in q for k in ("top seller", "best seller", "top selling", "top product")):
        top = analytics_service.top_sellers(db_path, owner_id, 5, 30)
        if not top:
            return {"intent": "top_sellers", "answer_text": "No sales in the last 30 days yet.",
                    "table_rows": [], "source": "sales in last 30 days."}
        return {"intent": "top_sellers",
                "answer_text": f"Top seller in the last 30 days: {top[0]['product_name']} — {top[0]['qty']} units, Rs. {top[0]['revenue']:,.0f}.",
                "table_rows": top,
                "source": "sales in last 30 days, ranked by quantity sold."}

    if "dead" in q:
        dead = [r for r in analytics_engine.classify_movement(db_path, owner_id) if r["movement_class"] == "Dead"]
        value = sum(r["capital_tied_up"] for r in dead)
        if not dead:
            return {"intent": "dead_stock", "answer_text": "No dead stock — every stocked product sold in the last 90 days.",
                    "table_rows": [], "source": "no sale in 90 days + stock > 0."}
        return {"intent": "dead_stock",
                "answer_text": f"{len(dead)} dead product(s), Rs. {value:,.0f} tied up: " +
                               ", ".join(r["product_name"] for r in dead) + ".",
                "table_rows": _rows_to_table(dead, ["product_name", "sku", "current_stock", "unit_price", "capital_tied_up"]),
                "source": "Dead = no sale in last 90 days and stock > 0."}

    if "slow" in q:
        slow = [r for r in analytics_engine.classify_movement(db_path, owner_id) if r["movement_class"] == "Slow"]
        if not slow:
            return {"intent": "slow_movers", "answer_text": "No slow-moving products right now.",
                    "table_rows": [], "source": "sold in 90 days, avg < 0.1/day in 30 days, stock > 0."}
        return {"intent": "slow_movers",
                "answer_text": f"{len(slow)} slow-moving product(s): " + ", ".join(r["product_name"] for r in slow) + ".",
                "table_rows": _rows_to_table(slow, ["product_name", "sku", "current_stock", "qty_sold_30d", "avg_daily_demand_30d"]),
                "source": "Slow = sold in 90 days, avg < 0.1/day in 30 days, stock > 0."}

    if "fast" in q:
        fast = [r for r in analytics_engine.classify_movement(db_path, owner_id) if r["movement_class"] == "Fast"]
        if not fast:
            return {"intent": "fast_movers", "answer_text": "No fast-moving products right now (avg >= 0.5/day in 30 days).",
                    "table_rows": [], "source": "Fast = avg daily demand >= 0.5/day in last 30 days."}
        return {"intent": "fast_movers",
                "answer_text": f"{len(fast)} fast-moving product(s): " + ", ".join(r["product_name"] for r in fast) + ".",
                "table_rows": _rows_to_table(fast, ["product_name", "sku", "current_stock", "qty_sold_30d", "avg_daily_demand_30d"]),
                "source": "Fast = avg daily demand >= 0.5/day in last 30 days."}

    if any(k in q for k in ("worth", "valuation", "inventory value", "how much inventory")):
        val = analytics_service.inventory_valuation(db_path, owner_id)
        return {"intent": "valuation",
                "answer_text": f"Your inventory is worth Rs. {val['total_value']:,.0f} across {len(val['products'])} product(s).",
                "table_rows": val["by_category"],
                "source": "SUM(current_stock x unit_price) from persisted products."}

    if "turnover" in q:
        t = analytics_engine.turnover(db_path, owner_id, 90)
        ratio = f"{t['turnover_ratio']:.2f}x" if t["turnover_ratio"] is not None else "— (no inventory value)"
        return {"intent": "turnover",
                "answer_text": f"Inventory turnover (90 days): {ratio}. Sales Rs. {t['sales_value']:,.0f} on inventory worth Rs. {t['inventory_value']:,.0f}.",
                "table_rows": _rows_to_table(t["rows"][:10], ["product_name", "sku", "current_stock", "revenue", "days_of_stock"]),
                "source": "Turnover = sales value (90d) / current inventory value."}

    if "supplier" in q:
        sup = analytics_engine.supplier_score(db_path, owner_id)
        if not sup:
            return {"intent": "suppliers", "answer_text": "No suppliers yet.",
                    "table_rows": [], "source": "suppliers + purchases tables."}
        best = sup[0]
        return {"intent": "suppliers",
                "answer_text": f"Top supplier by spend: {best['supplier']} — {best['purchases']} purchase(s), Rs. {best['spent']:,.0f} spent.",
                "table_rows": _rows_to_table(sup, ["supplier", "purchases", "units", "spent", "avg_unit_cost", "products_supplied", "last_purchase_date"]),
                "source": "Purchases grouped by supplier. No on-time % — delivery dates are not recorded."}

    if any(k in q for k in ("profit", "margin")):
        prof = analytics_engine.profitability(db_path, owner_id, 90)
        if not prof["rows"] or prof["total_revenue"] == 0:
            return {"intent": "profitability", "answer_text": "No sales in the last 90 days, so no estimated profit yet.",
                    "table_rows": [], "source": "Estimated profit = revenue - qty x latest purchase cost."}
        top = prof["rows"][0]
        return {"intent": "profitability",
                "answer_text": f"Estimated gross profit (90 days): Rs. {prof['total_gross_profit']:,.0f} on revenue Rs. {prof['total_revenue']:,.0f}. "
                               f"Top: {top['product_name']} — Rs. {top['gross_profit']:,.0f} ({top['margin_pct']:.1f}%). Estimated only — cost is the latest purchase cost.",
                "table_rows": _rows_to_table(prof["rows"], ["product_name", "sku", "qty_sold", "revenue", "unit_cost", "gross_profit", "margin_pct", "no_cost_data"]),
                "source": "Estimated: cost = latest purchase unit_cost; no purchase = cost = price, profit 0, flagged."}

    if "abc" in q:
        abc = analytics_engine.abc_classification(db_path, owner_id, 90)
        s = abc["summary"]
        return {"intent": "abc",
                "answer_text": f"ABC (90-day revenue Rs. {s['total_revenue']:,.0f}): A = {s['A']['count']} product(s), "
                               f"B = {s['B']['count']}, C = {s['C']['count']}.",
                "table_rows": _rows_to_table(abc["rows"], ["abc_class", "product_name", "sku", "revenue", "revenue_share_pct", "cumulative_pct"]),
                "source": "ABC Pareto: A covers 80% of revenue, B next to 95%, C rest."}

    if any(k in q for k in ("sales", "purchase", "comparison", "compare")):
        comp = analytics_engine.sales_vs_purchases(db_path, owner_id, 90)
        return {"intent": "sales_vs_purchases",
                "answer_text": f"Last 90 days: sales Rs. {comp['total_sales']:,.0f}, purchases Rs. {comp['total_purchases']:,.0f}.",
                "table_rows": comp["rows"],
                "source": "Monthly sales value vs purchase cost, last 90 days."}

    if any(k in q for k in ("how many product", "stock summary", "inventory summary",
                          "total stock", "stock level", "inventory overview",
                          "how much stock do i have", "stock status")):
        summ = analytics_service.dashboard_summary(db_path, owner_id)
        return {"intent": "stock_summary",
                "answer_text": f"You have {summ['total_products']} product(s), {summ['total_stock_units']} units in stock, "
                               f"worth Rs. {summ['inventory_value']:,.0f}. {summ['low_stock_count']} low-stock item(s).",
                "table_rows": [],
                "source": "Dashboard summary from persisted products and sales."}

    if any(k in q for k in ("help", "what can you", "options", "hello", "hi")):
        return {"intent": "help", "answer_text": _help_text(),
                "table_rows": [], "source": "Assistant capabilities list."}

    return {"intent": "unknown",
            "answer_text": "I can only answer from your inventory data — I do not guess or forecast. Try one of these:",
            "table_rows": [{"suggested_question": s} for s in SUGGESTED_QUESTIONS],
            "source": "Fallback: no matching intent. No numbers invented."}


def _help_text():
    return ("I am a rule-based helper (no ML, no external service). Ask me: " +
            ", ".join(SUGGESTED_QUESTIONS))
