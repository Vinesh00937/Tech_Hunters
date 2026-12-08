import pandas as pd
import streamlit as st
from services import category_service


def render(db_path, user):
    st.title("Category Management")
    uid = user["id"]
    cats = category_service.list_categories(db_path, uid)
    if cats:
        st.dataframe(pd.DataFrame(cats)[["name", "product_count"]], use_container_width=True, hide_index=True)
    else:
        st.info("No categories yet.")
    with st.form("add_category"):
        name = st.text_input("Category name", placeholder="e.g. Electronics", help="Required. One category groups similar products together.")
        if st.form_submit_button("Add Category", use_container_width=True):
            try:
                category_service.create_category(db_path, uid, name)
                st.success(f"Category '{name}' added.")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    if cats:
        st.subheader("Edit / Delete Category")
        selected = st.selectbox("Select category", cats, format_func=lambda c: c["name"])
        with st.form("edit_category"):
            new_name = st.text_input("New name", value=selected["name"])
            b1, b2 = st.columns(2)
            if b1.form_submit_button("Save", use_container_width=True):
                try:
                    category_service.update_category(db_path, uid, selected["id"], new_name)
                    st.success("Category updated.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if b2.form_submit_button("Delete", use_container_width=True):
                try:
                    category_service.delete_category(db_path, uid, selected["id"])
                    st.success("Category deleted.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
