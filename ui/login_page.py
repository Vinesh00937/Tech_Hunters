import streamlit as st
from auth.auth_service import login, register


def render(db_path):
    st.markdown("""<div class="hero-banner"><h1>📦 Smart Inventory and Stock Management System</h1>
        <p>Products, suppliers, purchases, sales, low-stock and reorder alerts — local Streamlit app.</p></div>""",
        unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="mini-card">📦<b>Products &amp; Stock</b>products, categories, suppliers, purchases &amp; sales</div>', unsafe_allow_html=True)
    c2.markdown('<div class="mini-card">🔐<b>Secure Login</b>bcrypt passwords + JWT, 2-hour token</div>', unsafe_allow_html=True)
    c3.markdown('<div class="mini-card">⚠️<b>Smart Alerts</b>low stock, reorder point &amp; analytics</div>', unsafe_allow_html=True)
    tab_login, tab_register = st.tabs(["Login", "Register"])
    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="ahmed@demo.pk", help="The email you registered with.")
            password = st.text_input("Password", type="password", help="Your password. It is never shown or stored as plain text.")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                try:
                    user, token = login(db_path, email, password)
                    st.session_state["token"] = token
                    st.session_state["user"] = user
                    st.success(f"Welcome back, {user['name']}!")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        with st.expander("Demo accounts (fictional data)"):
            st.code("ahmed@demo.pk / Demo1234  — Ahmed Retail\nsara@demo.pk / Demo1234  — Sara General Store")
            st.info("Run `python seed.py` first if these accounts do not exist yet.")
    with tab_register:
        with st.form("register_form"):
            name = st.text_input("Full name / Shop name", placeholder="e.g. Ahmed Retail", help="Required, at least 2 characters. Shown on your dashboard.")
            email = st.text_input("Email", key="reg_email", placeholder="e.g. ahmed@demo.pk", help="Required. One account per email.")
            password = st.text_input("Password (min 8 characters)", type="password", key="reg_pw", help="At least 8 characters. Use a password you do not use elsewhere.")
            submitted = st.form_submit_button("Create account", use_container_width=True)
            if submitted:
                try:
                    user = register(db_path, name, email, password)
                    st.success(f"Account created for {user['name']}. Please log in.")
                except Exception as e:
                    st.error(str(e))
