"""Low-Stock Alerts — severity tiers with days-left, sorted by urgency."""
import pandas as pd
import streamlit as st
from services import analytics_engine


def render(db_path, user):
    st.title("Low-Stock Alerts")
    st.caption("CRITICAL: stock = 0 · LOW: stock <= minimum stock · WATCH: stock <= reorder point. "
               "Days-left = stock / avg daily demand (— when there is no demand).")
    uid = user["id"]
    tiers = analytics_engine.low_stock_tiers(db_path, uid)
    alert = [t for t in tiers if t["tier"] != "OK"]
    choice = st.selectbox("Show severity", ["All alerts", "CRITICAL", "LOW", "WATCH"])
    shown = alert if choice == "All alerts" else [t for t in alert if t["tier"] == choice]
    if not alert:
        st.success("All products are above their minimum stock level.")
        return
    st.warning(f"{len(alert)} product(s) need attention — most urgent first.")
    for t in shown:
        badge = {"CRITICAL": "🔴 CRITICAL", "LOW": "🟠 LOW", "WATCH": "🟡 WATCH"}[t["tier"]]
        days = f"{t['days_left']} days left" if t["days_left"] is not None else "no demand history"
        msg = (f"{badge} \u2014 {t['product_name']} ({t['sku']}): stock {t['current_stock']}, "
               f"minimum {t['min_stock']}, ROP {t['reorder_point']}, {days}. "
               f"Suggested order: {t['suggested_qty']} units from {t.get('supplier_name') or '\u2014'}.")
        # Colour matches severity: red only for CRITICAL, amber for LOW, blue for WATCH.
        if t["tier"] == "CRITICAL":
            st.error(msg)
        elif t["tier"] == "LOW":
            st.warning(msg)
        else:
            st.info(msg)
    if shown:
        st.dataframe(pd.DataFrame(shown)[["tier", "sku", "product_name", "current_stock", "min_stock",
                                           "reorder_point", "days_left", "suggested_qty", "supplier_name"]],
                     use_container_width=True, hide_index=True)
