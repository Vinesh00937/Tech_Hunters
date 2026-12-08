"""Dashboard — screenshot style: green gradient banner, mint KPI cards,
blue bar charts. All numbers from persisted Smart Inventory data only.
No Pharma / medicine / expiry data, no AI forecasting (both out of scope)."""
from datetime import date, timedelta
from html import escape as _escape

import pandas as pd
import plotly.express as px
import streamlit as st
from services import (analytics_engine, analytics_service,
                      product_service, sale_service)
from ui import assistant_panel


def _white(fig):
    """Force white chart background (never black), whatever the browser theme is."""
    fig.update_layout(template="plotly_white", paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(color="#0F172A"),
                      title_font=dict(color="#0F2440"))
    return fig


def render(db_path, user):
    uid = user["id"]
    products = product_service.list_products(db_path, uid)

    st.markdown(
        f"""<div class="hero-banner"><h1>📊 Dashboard</h1>
        <p>Your store at a glance — stock, sales, alerts and analytics.</p>
        <p>Signed in as {_escape(user['name'])}</p></div>""",
        unsafe_allow_html=True)

    # Global filters: period drives sales charts; category/supplier filter
    # the ABC and valuation tables below (labelled honestly in the caption).
    f1, f2, f3 = st.columns(3)
    days = f1.selectbox("Period", [7, 30, 90], index=1, format_func=lambda d: f"Last {d} days")
    categories = ["All"] + sorted({p.get("category_name") or "Uncategorised" for p in products})
    cat_filter = f2.selectbox("Category", categories)
    suppliers = ["All"] + sorted({p.get("supplier_name") for p in products if p.get("supplier_name")})
    sup_filter = f3.selectbox("Supplier", suppliers)
    st.caption("Period applies to sales charts. Category / Supplier filter the ABC and valuation tables below.")

    summary = analytics_service.dashboard_summary(db_path, uid)
    delta = analytics_engine.sales_delta(db_path, uid, 30)
    movement = analytics_engine.classify_movement(db_path, uid)
    dead = [r for r in movement if r["movement_class"] == "Dead"]
    dead_value = sum(r["capital_tied_up"] for r in dead)
    start = (date.today() - timedelta(days=days)).isoformat()
    period_sales = [s for s in sale_service.list_sales(db_path, uid) if s["sale_date"] >= start]
    period_value = sum(s["quantity"] * s["unit_price"] for s in period_sales)

    # KPI row 1 — like the screenshot: Products / Units / Stock Value / Sales Revenue.
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📦 Products", summary["total_products"], f"{summary['low_stock_count']} low-stock")
    c2.metric("🧾 Units in Stock", f"{summary['total_stock_units']:,}", "across all products")
    c3.metric("💰 Stock Value", f"Rs. {summary['inventory_value']:,.0f}", "at retail price")
    c4.metric("🛒 Sales Revenue", f"Rs. {period_value:,.0f}", f"{len(period_sales)} sale record(s)")

    # KPI row 2 — Low Stock and Dead Stock (NOT Expired: expiry is Pharma, out of scope).
    d1, d2 = st.columns(2)
    d1.metric("⚠️ Low Stock", summary["low_stock_count"], "at or below minimum")
    d2.metric("🕸️ Dead Stock", len(dead), f"Rs. {dead_value:,.0f} tied up" if dead_value else "None")

    tiers = [t for t in analytics_engine.low_stock_tiers(db_path, uid) if t["tier"] != "OK"]
    if tiers:
        st.warning("⚠️ Low stock: " + ", ".join(
            f"{t['product_name']} ({t['tier']}, stock {t['current_stock']})" for t in tiers[:5]))

    # Charts row — like the screenshot: Stock by category + Top 5 by stock value (blue bars).
    col1, col2 = st.columns(2)
    with col1:
        val = analytics_service.inventory_valuation(db_path, uid)
        by_cat = val["by_category"]
        if cat_filter != "All":
            by_cat = [b for b in by_cat if b["category"] == cat_filter]
        if by_cat:
            fig = _white(px.bar(pd.DataFrame(by_cat), x="category", y="value",
                         color_discrete_sequence=["#2563EB"],
                         title="Stock by category", labels={"value": "Rs.", "category": ""}))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No inventory value to show for this filter.")
    with col2:
        top_value = sorted(val["products"], key=lambda p: -p["value"])[:5]
        if top_value:
            fig = _white(px.bar(pd.DataFrame(top_value), x="name", y="value",
                         color_discrete_sequence=["#2563EB"],
                         title="Top 5 products by stock value", labels={"value": "Rs.", "name": ""}))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No products yet.")

    # Sales vs Purchases (kept for FR-10 analytics).
    comp = analytics_engine.sales_vs_purchases(db_path, uid, 90)
    df = pd.DataFrame(comp["rows"])
    if not df.empty and (df["sales_value"].sum() or df["purchase_cost"].sum()):
        fig = _white(px.bar(df, x="month", y=["sales_value", "purchase_cost"], barmode="group",
                     color_discrete_sequence=["#0F766E", "#0F2440"],
                     title="Sales vs Purchases — Last 90 Days (Rs.)",
                     labels={"value": "Rs.", "month": "Month", "variable": ""}))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No sales or purchases in the last 90 days yet.")

    # ABC summary + Top sellers + Alerts.
    col3, col4, col5 = st.columns(3)
    with col3:
        st.subheader("ABC Summary (90d)")
        abc = analytics_engine.abc_classification(db_path, uid, 90)
        rows = abc["rows"]
        if cat_filter != "All":
            rows = [r for r in rows if r["category"] == cat_filter]
        if sup_filter != "All":
            rows = [r for r in rows if any(p["sku"] == r["sku"] and p.get("supplier_name") == sup_filter for p in products)]
        if rows:
            st.dataframe(pd.DataFrame(rows)[["abc_class", "product_name", "revenue", "revenue_share_pct"]],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No products for this filter.")
    with col4:
        st.subheader(f"Top Sellers ({days} days)")
        top = analytics_service.top_sellers(db_path, uid, 5, days)
        if top:
            st.dataframe(pd.DataFrame(top)[["product_name", "sku", "qty", "revenue"]],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No sales in this period yet.")
    with col5:
        st.subheader("Alerts")
        if tiers:
            st.dataframe(pd.DataFrame(tiers)[["tier", "product_name", "current_stock", "days_left"]],
                         use_container_width=True, hide_index=True)
        else:
            st.success("No alerts — all stock is healthy.")

    assistant_panel.render(db_path, user)
