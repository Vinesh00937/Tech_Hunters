"""Reorder Recommendations — ROP with severity tier, days-left and urgency order."""
import pandas as pd
import streamlit as st
from services import analytics_engine


def render(db_path, user):
    st.title("Reorder Recommendations")
    st.caption("Reorder Point = (Average Daily Demand x Lead Time) + Safety Stock. "
               "Safety Stock = Average Daily Demand x 2 days. "
               "If there are no sales in the last 30 days, ROP = minimum stock. "
               "Rows are sorted by urgency: CRITICAL first, then fewest days-left.")
    recs = analytics_engine.low_stock_tiers(db_path, user["id"])
    if not recs:
        st.info("No products yet.")
        return
    df = pd.DataFrame(recs)
    st.dataframe(df[["tier", "sku", "product_name", "current_stock", "min_stock", "avg_daily_demand",
                     "lead_time_days", "safety_stock", "reorder_point", "suggested_qty", "days_left", "supplier_name"]],
                 use_container_width=True, hide_index=True)
    need = [r for r in recs if r["tier"] in ("CRITICAL", "LOW", "WATCH")]
    if need:
        st.warning(f"{len(need)} product(s) need reordering.")
        for r in need:
            days = f"{r['days_left']} days left" if r["days_left"] is not None else "no demand history"
            st.info(f"{r['tier']} — {r['product_name']}: order {r['suggested_qty']} units "
                    f"(ROP {r['reorder_point']}, stock {r['current_stock']}, {days}). "
                    f"Supplier: {r.get('supplier_name') or '—'}")
    else:
        st.success("No reorders needed right now.")
