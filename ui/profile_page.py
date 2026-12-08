import streamlit as st
from html import escape as _escape


def render(db_path, user):
    st.title("User Profile")
    st.write(f"**Name:** {_escape(user['name'])}")
    st.write(f"**Email:** {_escape(user['email'])}")
    st.write(f"**User ID:** {user['id']}")
    st.info("Your data is private: every product, supplier, purchase and sale is owned by your account only.")
    if st.button("Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()
