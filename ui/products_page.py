from datetime import date

import pandas as pd
import streamlit as st
from services import category_service, product_service, supplier_service


def render(db_path, user):
    st.title("Product Management")
    uid = user["id"]
    products = product_service.list_products(db_path, uid)
    categories = category_service.list_categories(db_path, uid)
    suppliers = supplier_service.list_suppliers(db_path, uid)

    # Search / filter / sort
    col1, col2, col3 = st.columns(3)
    query = col1.text_input("Search by name or SKU", "")
    cat_filter = col2.selectbox("Category", ["All"] + [c["name"] for c in categories])
    status_filter = col3.selectbox("Stock status", ["All", "Low stock", "In stock"])
    filtered = products
    if query:
        q = query.lower()
        filtered = [p for p in filtered if q in p["name"].lower() or q in p["sku"].lower()]
    if cat_filter != "All":
        filtered = [p for p in filtered if p.get("category_name") == cat_filter]
    if status_filter == "Low stock":
        filtered = [p for p in filtered if p["current_stock"] <= p["min_stock"]]
    elif status_filter == "In stock":
        filtered = [p for p in filtered if p["current_stock"] > p["min_stock"]]

    if filtered:
        df = pd.DataFrame(filtered)
        df["status"] = df.apply(lambda r: "LOW" if r["current_stock"] <= r["min_stock"] else "OK", axis=1)
        cols = [c for c in ["sku", "name", "category_name", "supplier_name", "unit_price", "current_stock", "min_stock", "lead_time_days", "status"] if c in df.columns]
        st.dataframe(df[cols], use_container_width=True, hide_index=True)
    else:
        st.info("No products found. Add your first product below.")

    st.subheader("Add Product")
    if not categories:
        st.warning("Create a category first on the Categories page.")
    else:
        with st.form("add_product"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Product name", placeholder="e.g. Wireless Mouse", help="Required. The name shown on the dashboard, reports and sales.")
            sku = c2.text_input("SKU (unique code)", placeholder="e.g. AHM-001", help="Required, unique for your account. Use short codes you can read aloud.")
            cat = c1.selectbox("Category", categories, format_func=lambda c: c["name"])
            sup = c2.selectbox("Supplier (optional)", [None] + suppliers, format_func=lambda s: "— None —" if s is None else s["name"])
            price = c1.number_input("Unit price (Rs.)", min_value=0.0, step=1.0, help="Selling price in rupees. 0 is allowed.")
            opening = c2.number_input("Opening stock", min_value=0, step=1, help="How many units you have now, before any purchase is recorded.")
            min_stock = c1.number_input("Minimum stock", min_value=0, step=1, value=5, help="Alert when stock is at or below this number.")
            lead = c2.number_input("Lead time (days)", min_value=0, step=1, value=3, help="Days your supplier usually takes to deliver. Used for the reorder point.")
            if st.form_submit_button("Add Product", use_container_width=True):
                try:
                    product_service.create_product(db_path, uid, name, sku, cat["id"], sup["id"] if sup else None, price, opening, min_stock, lead)
                    st.success(f"Product '{name}' added.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Edit / Delete Product")
    if products:
        selected = st.selectbox("Select product", products, format_func=lambda p: f"{p['sku']} — {p['name']} (stock {p['current_stock']})")
        with st.form("edit_product"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Name", value=selected["name"])
            sku = c2.text_input("SKU", value=selected["sku"])
            price = c1.number_input("Unit price (Rs.)", min_value=0.0, step=1.0, value=float(selected["unit_price"]))
            min_stock = c2.number_input("Minimum stock", min_value=0, step=1, value=int(selected["min_stock"]))
            lead = c1.number_input("Lead time (days)", min_value=0, step=1, value=int(selected["lead_time_days"]))
            cat = c2.selectbox("Category", categories, index=[c["id"] for c in categories].index(selected["category_id"]) if selected["category_id"] in [c["id"] for c in categories] else 0, format_func=lambda c: c["name"])
            sup_options = [None] + suppliers
            sup_index = [s["id"] if s else None for s in sup_options].index(selected.get("supplier_id")) if selected.get("supplier_id") in [s["id"] if s else None for s in sup_options] else 0
            sup_edit = st.selectbox("Supplier", sup_options, index=sup_index, format_func=lambda s: "— None —" if s is None else s["name"])
            b1, b2 = st.columns(2)
            if b1.form_submit_button("Save Changes", use_container_width=True):
                try:
                    product_service.update_product(db_path, uid, selected["id"], name=name, sku=sku, unit_price=price, min_stock=min_stock, lead_time_days=lead, category_id=cat["id"], supplier_id=sup_edit["id"] if sup_edit else None)
                    st.success("Product updated.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if b2.form_submit_button("Delete Product", use_container_width=True):
                try:
                    product_service.delete_product(db_path, uid, selected["id"])
                    st.success("Product deleted.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
