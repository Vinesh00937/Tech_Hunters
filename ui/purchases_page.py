from datetime import date

import pandas as pd
import streamlit as st
from services import product_service, purchase_service, supplier_service


def render(db_path, user):
    st.title("Purchase Management — Stock In")
    uid = user["id"]
    products = product_service.list_products(db_path, uid)
    suppliers = supplier_service.list_suppliers(db_path, uid)
    if not products or not suppliers:
        st.warning("Add at least one product and one supplier first.")
    else:
        with st.form("add_purchase"):
            c1, c2 = st.columns(2)
            product = c1.selectbox("Product", products, format_func=lambda p: f"{p['sku']} — {p['name']} (stock {p['current_stock']})")
            supplier = c2.selectbox("Supplier", suppliers, format_func=lambda s: s["name"])
            qty = c1.number_input("Quantity received", min_value=1, step=1, help="Must be 1 or more. Stock increases by exactly this number.")
            cost = c2.number_input("Unit cost (Rs.)", min_value=0.0, step=1.0, value=float(product["unit_price"]), help="What you paid per unit. Used for estimated profitability.")
            pdate = c1.date_input("Purchase date", value=date.today(), help="Date the stock arrived.")
            if st.form_submit_button("Record Purchase — Stock Increases", use_container_width=True):
                try:
                    purchase_service.create_purchase(db_path, uid, product["id"], supplier["id"], int(qty), float(cost), pdate)
                    st.success(f"Purchase recorded. Stock for {product['name']} increased by {int(qty)}.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    st.subheader("Purchase History")
    purchases = purchase_service.list_purchases(db_path, uid)
    if purchases:
        df = pd.DataFrame(purchases)
        df["total_cost"] = df["quantity"] * df["unit_cost"]
        st.dataframe(df[["purchase_date", "product_name", "sku", "supplier_name", "quantity", "unit_cost", "total_cost"]], use_container_width=True, hide_index=True)
    else:
        st.info("No purchases yet.")
