import pandas as pd
import streamlit as st
from services import product_service, stock_service


def render(db_path, user):
    st.title("Stock Management")
    uid = user["id"]
    summary = stock_service.get_stock_summary(db_path, uid)
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Products", summary["total_products"])
    c2.metric("Total Stock Units", summary["total_stock_units"])
    c3.metric("Inventory Value (Rs.)", f"{summary['inventory_value']:,.0f}")
    products = product_service.list_products(db_path, uid)
    if products:
        df = pd.DataFrame(products)
        df["value"] = df["current_stock"] * df["unit_price"]
        df["status"] = df.apply(lambda r: "LOW" if r["current_stock"] <= r["min_stock"] else "OK", axis=1)
        st.dataframe(df[["sku", "name", "category_name", "current_stock", "min_stock", "unit_price", "value", "status"]], use_container_width=True, hide_index=True)
    st.subheader("Stock Movement History")
    prod_filter = st.selectbox("Filter by product", ["All"] + products, format_func=lambda p: "All products" if p == "All" else f"{p['sku']} — {p['name']}")
    pid = None if prod_filter == "All" else prod_filter["id"]
    movements = stock_service.list_movements(db_path, uid, pid)
    if movements:
        st.dataframe(pd.DataFrame(movements)[["created_at", "product_name", "movement_type", "quantity_change", "stock_after", "reference_type"]], use_container_width=True, hide_index=True)
    else:
        st.info("No stock movements yet.")
