"""Inventory Analytics — tabs: Overview | ABC | Fast/Slow/Dead |
Profitability | Suppliers | Turnover. Every tab has 1 chart + 1 table."""
import pandas as pd
import plotly.express as px
import streamlit as st
from services import analytics_engine, analytics_service


def _white(fig):
    fig.update_layout(template="plotly_white", paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(color="#0F172A"),
                      title_font=dict(color="#0F2440"))
    return fig


def _chart_or_info(fig, empty_msg):
    if fig is not None:
        st.plotly_chart(_white(fig), use_container_width=True)
    else:
        st.info(empty_msg)


def render(db_path, user):
    st.title("Inventory Analytics")
    uid = user["id"]
    days = st.selectbox("Period", [7, 30, 90], index=1, format_func=lambda d: f"Last {d} days")
    tabs = st.tabs(["Overview", "ABC", "Fast / Slow / Dead", "Profitability", "Suppliers", "Turnover"])

    with tabs[0]:  # Overview
        trend = analytics_service.sales_trend(db_path, uid, days)
        df = pd.DataFrame(trend)
        _chart_or_info(
            px.bar(df, x="date", y="value", color_discrete_sequence=["#0F2440"], title=f"Sales by Day — Last {days} Days (Rs.)") if df["value"].sum() else None,
            "No sales in this period yet.")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Top Sellers")
            top = analytics_service.top_sellers(db_path, uid, 5, days)
            if top:
                st.dataframe(pd.DataFrame(top)[["product_name", "qty", "revenue"]], use_container_width=True, hide_index=True)
            else:
                st.info("No sales in this period.")
        with c2:
            st.subheader("Sales by Category")
            by_cat = analytics_service.sales_by_category(db_path, uid, days)
            if by_cat:
                st.dataframe(pd.DataFrame(by_cat), use_container_width=True, hide_index=True)
            else:
                st.info("No category sales in this period.")

    with tabs[1]:  # ABC
        abc = analytics_engine.abc_classification(db_path, uid, 90)
        s = abc["summary"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Class A", f"{s['A']['count']} products", f"Rs. {s['A']['revenue']:,.0f}")
        c2.metric("Class B", f"{s['B']['count']} products", f"Rs. {s['B']['revenue']:,.0f}")
        c3.metric("Class C", f"{s['C']['count']} products", f"Rs. {s['C']['revenue']:,.0f}")
        df = pd.DataFrame([{"class": k, "revenue": v["revenue"]} for k, v in s.items() if k in ("A", "B", "C")])
        _chart_or_info(
            px.bar(df, x="class", y="revenue", color_discrete_sequence=["#0F2440"], title="Revenue by ABC Class (90 days)") if df["revenue"].sum() else None,
            "No sales revenue in the last 90 days — all products are Class C.")
        st.dataframe(pd.DataFrame(abc["rows"])[["abc_class", "product_name", "sku", "qty_sold", "revenue", "revenue_share_pct", "cumulative_pct"]],
                     use_container_width=True, hide_index=True)
        st.caption("ABC Pareto: A covers 80% of revenue, B next to 95%, C the rest. No sales in 90 days = C.")

    with tabs[2]:  # Fast / Slow / Dead
        rows = analytics_engine.classify_movement(db_path, uid)
        counts = {c: sum(1 for r in rows if r["movement_class"] == c) for c in ("Fast", "Slow", "Dead", "Normal")}
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Fast", counts["Fast"]); c2.metric("Slow", counts["Slow"])
        c3.metric("Dead", counts["Dead"]); c4.metric("Normal", counts["Normal"])
        df = pd.DataFrame([{"class": k, "count": v} for k, v in counts.items()])
        st.plotly_chart(_white(px.bar(df, x="class", y="count", color_discrete_sequence=["#0F2440"], title="Products by Movement Class")), use_container_width=True)
        choice = st.selectbox("Show class", ["All", "Fast", "Slow", "Dead", "Normal"])
        shown = rows if choice == "All" else [r for r in rows if r["movement_class"] == choice]
        st.dataframe(pd.DataFrame(shown)[["movement_class", "product_name", "sku", "current_stock", "qty_sold_30d", "qty_sold_90d", "avg_daily_demand_30d", "capital_tied_up"]],
                     use_container_width=True, hide_index=True)
        st.caption("Fast: avg >= 0.5/day (30d). Slow: sold in 90d, avg < 0.1/day (30d), stock > 0. Dead: no sale in 90d, stock > 0.")

    with tabs[3]:  # Profitability (estimated)
        st.caption("⚠️ Estimated only — cost is the latest purchase cost. No purchase ever = cost = price, profit 0, flagged.")
        prof = analytics_engine.profitability(db_path, uid, 90)
        c1, c2 = st.columns(2)
        c1.metric("Total Revenue (90d)", f"Rs. {prof['total_revenue']:,.0f}")
        c2.metric("Estimated Gross Profit (90d)", f"Rs. {prof['total_gross_profit']:,.0f}")
        df = pd.DataFrame(prof["rows"])
        _chart_or_info(
            px.bar(df.head(10), x="product_name", y="gross_profit", color_discrete_sequence=["#0F766E"], title="Estimated Gross Profit — Top 10") if not df.empty and df["gross_profit"].sum() else None,
            "No estimated profit yet — add sales and purchases first.")
        st.dataframe(df[["product_name", "sku", "qty_sold", "revenue", "unit_cost", "gross_profit", "margin_pct", "no_cost_data"]],
                     use_container_width=True, hide_index=True)

    with tabs[4]:  # Suppliers
        sup = analytics_engine.supplier_score(db_path, uid)
        if sup:
            df = pd.DataFrame(sup)
            st.plotly_chart(_white(px.bar(df, x="supplier", y="spent", color_discrete_sequence=["#0F2440"], title="Total Spent by Supplier (Rs.)")), use_container_width=True)
            st.dataframe(df[["supplier", "purchases", "units", "spent", "avg_unit_cost", "products_supplied", "last_purchase_date"]],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No suppliers yet.")
        st.caption("Based only on recorded purchases. No on-time % — delivery dates are not recorded.")

    with tabs[5]:  # Turnover
        t = analytics_engine.turnover(db_path, uid, 90)
        c1, c2, c3 = st.columns(3)
        c1.metric("Turnover (90d)", f"{t['turnover_ratio']:.2f}x" if t["turnover_ratio"] is not None else "—")
        c2.metric("Sales Value (90d)", f"Rs. {t['sales_value']:,.0f}")
        c3.metric("Inventory Value", f"Rs. {t['inventory_value']:,.0f}")
        df = pd.DataFrame(t["rows"])
        _chart_or_info(
            px.bar(df, x="product_name", y="days_of_stock", color_discrete_sequence=["#0F766E"], title="Days of Stock per Product (90d avg demand)") if not df.empty and df["days_of_stock"].notna().any() else None,
            "No demand in the last 90 days, so days of stock cannot be calculated.")
        st.dataframe(df[["product_name", "sku", "current_stock", "qty_sold", "revenue", "avg_daily_demand", "days_of_stock"]],
                     use_container_width=True, hide_index=True)
        st.caption("Turnover = sales value (90d) / current inventory value. Days of stock = stock / avg daily demand; — when demand is 0.")
