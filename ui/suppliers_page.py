import pandas as pd
import streamlit as st
from services import supplier_service


def render(db_path, user):
    st.title("Supplier Management")
    uid = user["id"]
    sups = supplier_service.list_suppliers(db_path, uid)
    if sups:
        df = pd.DataFrame(sups)
        st.dataframe(df[["name", "phone", "email", "address", "product_count", "purchase_count"]], use_container_width=True, hide_index=True)
    else:
        st.info("No suppliers yet.")
    with st.form("add_supplier"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Supplier name", placeholder="e.g. TechWorld Suppliers", help="Required.")
        phone = c2.text_input("Phone (optional)", placeholder="e.g. 0300-1111111", help="Optional.")
        email = c1.text_input("Email (optional)", placeholder="e.g. sales@example.com", help="Optional.")
        address = c2.text_input("Address (optional)", placeholder="e.g. Larkana", help="Optional.")
        if st.form_submit_button("Add Supplier", use_container_width=True):
            try:
                supplier_service.create_supplier(db_path, uid, name, phone, email, address)
                st.success(f"Supplier '{name}' added.")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    if sups:
        st.subheader("Edit / Delete Supplier")
        selected = st.selectbox("Select supplier", sups, format_func=lambda s: s["name"])
        with st.form("edit_supplier"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Name", value=selected["name"])
            phone = c2.text_input("Phone", value=selected.get("phone") or "")
            email = c1.text_input("Email", value=selected.get("email") or "")
            address = c2.text_input("Address", value=selected.get("address") or "")
            b1, b2 = st.columns(2)
            if b1.form_submit_button("Save", use_container_width=True):
                try:
                    supplier_service.update_supplier(db_path, uid, selected["id"], name, phone, email, address)
                    st.success("Supplier updated.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if b2.form_submit_button("Delete", use_container_width=True):
                try:
                    supplier_service.delete_supplier(db_path, uid, selected["id"])
                    st.success("Supplier deleted.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
