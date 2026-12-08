"""Reports and Export — owner-filtered CSVs via services/export_service.py."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from services import export_service, product_service, purchase_service, sale_service, stock_service


def render(db_path, user):
    st.title("Reports and Export")
    st.caption("Exports contain only your own records.")
    uid = user["id"]
    end = date.today()
    start = st.date_input("From", value=end - timedelta(days=30))
    end_in = st.date_input("To", value=end)
    if start > end_in:
        st.error("From date must be on or before To date.")
        return
    products = product_service.list_products(db_path, uid)
    purchases = [p for p in purchase_service.list_purchases(db_path, uid) if str(start) <= p["purchase_date"] <= str(end_in)]
    sales = [s for s in sale_service.list_sales(db_path, uid) if str(start) <= s["sale_date"] <= str(end_in)]
    movements = stock_service.list_movements(db_path, uid, limit=500, start=start, end=end_in)

    st.subheader("Inventory Report")
    if products:
        df = pd.DataFrame(products)
        df["value"] = df["current_stock"] * df["unit_price"]
        st.dataframe(df[["sku", "name", "category_name", "current_stock", "min_stock", "unit_price", "value"]], use_container_width=True, hide_index=True)
        st.download_button("Download Inventory CSV", export_service.inventory_csv(db_path, uid),
                           "inventory_report.csv", "text/csv", use_container_width=True)
    else:
        st.info("No products yet.")
    st.subheader(f"Purchases ({start} to {end_in})")
    if purchases:
        df = pd.DataFrame(purchases)
        df["total_cost"] = df["quantity"] * df["unit_cost"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Download Purchases CSV", export_service.purchases_csv(db_path, uid, start, end_in),
                           "purchases_report.csv", "text/csv", use_container_width=True)
    else:
        st.info("No purchases in this period.")
    st.subheader(f"Sales ({start} to {end_in})")
    if sales:
        df = pd.DataFrame(sales)
        df["total"] = df["quantity"] * df["unit_price"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Download Sales CSV", export_service.sales_csv(db_path, uid, start, end_in),
                           "sales_report.csv", "text/csv", use_container_width=True)
    else:
        st.info("No sales in this period.")

    st.subheader("Advanced Reports (90 days)")
    c1, c2, c3 = st.columns(3)
    c1.download_button("Download ABC CSV", export_service.abc_csv(db_path, uid, 90),
                       "abc_report.csv", "text/csv", use_container_width=True)
    c2.download_button("Download Dead Stock CSV", export_service.dead_stock_csv(db_path, uid),
                       "dead_stock_report.csv", "text/csv", use_container_width=True)
    c3.download_button("Download Profitability CSV", export_service.profitability_csv(db_path, uid, 90),
                       "profitability_report.csv", "text/csv", use_container_width=True)
    st.caption("Profitability is estimated only — cost is the latest purchase cost.")

    st.subheader(f"Stock Movements ({start} to {end_in})")
    if movements:
        st.dataframe(pd.DataFrame(movements), use_container_width=True, hide_index=True)
    else:
        st.info("No stock movements yet.")
