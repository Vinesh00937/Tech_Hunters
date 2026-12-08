from datetime import date

import pandas as pd
import streamlit as st
from services import product_service, sale_service


def render(db_path, user):
    st.title("Sales Management — Stock Out")
    uid = user["id"]
    products = product_service.list_products(db_path, uid)
    if not products:
        st.warning("Add a product first.")
    else:
        with st.form("add_sale"):
            c1, c2 = st.columns(2)
            product = c1.selectbox("Product", products, format_func=lambda p: f"{p['sku']} — {p['name']} (stock {p['current_stock']})")
            qty = c2.number_input("Quantity sold", min_value=1, step=1, help="Cannot be more than current stock — the sale is blocked if it is.")
            price = c1.number_input("Unit price (Rs.)", min_value=0.0, step=1.0, value=float(product["unit_price"]), help="Selling price for this sale.")
            sdate = c2.date_input("Sale date", value=date.today(), help="Date the sale happened.")
            ref = st.text_input("Reference (optional)", value="", placeholder="e.g. INV-001", help="Optional. A bill or receipt number, if you have one.")
            if st.form_submit_button("Record Sale — Stock Decreases", use_container_width=True):
                try:
                    sale_service.create_sale(db_path, uid, product["id"], int(qty), float(price), sdate, ref)
                    st.success(f"Sale recorded. Stock for {product['name']} decreased by {int(qty)}.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    st.subheader("Sales History")
    sales = sale_service.list_sales(db_path, uid)
    if sales:
        df = pd.DataFrame(sales)
        df["total"] = df["quantity"] * df["unit_price"]
        st.dataframe(df[["sale_date", "product_name", "sku", "quantity", "unit_price", "total", "reference"]], use_container_width=True, hide_index=True)
    else:
        st.info("No sales yet.")
