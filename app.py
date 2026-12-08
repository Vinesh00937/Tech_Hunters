"""Smart Inventory and Stock Management System — Streamlit entry point.

Sidebar navigation for all 12 pages (+ Login). The JWT in st.session_state
is validated on every run; an invalid/expired token returns to Login.
Premium theme: dark navy sidebar, white KPI cards.
"""
import streamlit as st
from html import escape as _escape

from auth.jwt_service import validate_token
from config import DB_PATH
from database import init_db
from ui import (alerts_page, analytics_page, categories_page, dashboard_page,
                login_page, products_page, profile_page, purchases_page,
                reorder_page, reports_page, sales_page, stock_page, suppliers_page)

PAGES = {
    "Dashboard": dashboard_page,
    "Products": products_page,
    "Categories": categories_page,
    "Suppliers": suppliers_page,
    "Purchases": purchases_page,
    "Sales": sales_page,
    "Stock": stock_page,
    "Low-Stock Alerts": alerts_page,
    "Reorder Recommendations": reorder_page,
    "Analytics": analytics_page,
    "Reports & Export": reports_page,
    "Profile / Logout": profile_page,
}

# Theme (see THEME.md): navy + teal, high contrast for projector / jury demo.
# Navy #0F2440 on white = 15.6:1, teal #0F766E on white = 5.5:1,
# body text #0F172A on white = 17.9:1, secondary #475569 on white = 7.6:1.
# All pass WCAG AA (4.5:1 for normal text). No neon / pastel-only status:
# status is always text + colour, never colour alone.
CHART_COLORS = ["#2563EB", "#0F766E", "#0F2440", "#D97706"]
# Dashboard bars in the reference screenshots are bright blue #2563EB.
PREMIUM_CSS = """
<style>
.stApp { background-color: #f8fafc; color: #0f172a; }
[data-testid="stHeader"] { background-color: #f8fafc; color: #0f172a; }
[data-testid="stSidebar"] { background-color: #f8fafc; }
[data-testid="stSidebar"] * { color: #0f172a !important; }
[data-testid="stSidebar"] .stRadio label { color: #0f172a !important; }
[data-testid="stMetric"] {
    background-color: #eaf6f3; border: 1px solid #cfe8e0;
    border-radius: 12px; padding: 12px 16px;
    box-shadow: 0 1px 3px rgba(15, 36, 64, 0.10);
}
[data-testid="stMetric"] label { color: #475569 !important; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; font-size: 0.78rem; }
[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #0f2440 !important; }
h1, h2, h3 { color: #0f2440; }
p, li, label { color: #0f172a; }
.stButton > button { background-color: #0f2440; color: #ffffff; border-radius: 8px; border: 1px solid #0f2440; font-weight: 600; }
.stButton > button:hover { background-color: #1a3a5c; color: #ffffff; }
.stDownloadButton > button { background-color: #0f766e; color: #ffffff; border-radius: 8px; border: 1px solid #0f766e; font-weight: 600; }
.stDownloadButton > button:hover { background-color: #0b5e54; color: #ffffff; }
a { color: #0f766e; }
.hero-banner { background: linear-gradient(90deg, #0f766e 0%, #059669 55%, #22c55e 100%); border-radius: 16px; padding: 26px 30px; color: #ffffff; margin-bottom: 18px; }
.hero-banner h1 { color: #ffffff !important; margin: 0; font-size: 2rem; }
.hero-banner p { color: #ffffff !important; margin: 6px 0 0 0; }
.mini-card { background-color: #eaf6f3; border: 1px solid #cfe8e0; border-radius: 12px; padding: 16px; text-align: center; color: #0f172a; }
.mini-card b { display: block; font-size: 1.05rem; margin: 6px 0 2px 0; }
/* Design system v3 — actually applied 2026-12-08 (v2 was documented in
   THEME.md but the CSS never landed in this file; verified by grep). */
h1 { font-weight: 800; letter-spacing: -0.01em; }
h2, h3 { font-weight: 700; }
.stTextInput input, .stNumberInput input, .stSelectbox [data-baseweb="select"] > div, .stTextArea textarea, .stDateInput input {
    border-radius: 10px !important;
}
.stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus {
    border-color: #0f766e !important;
    box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.18) !important;
}
:focus-visible { outline: 3px solid #0f766e !important; outline-offset: 2px; }
[data-testid="stMetric"] { transition: transform 0.15s ease, box-shadow 0.15s ease; }
[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(15, 36, 64, 0.14); }
.stButton > button, .stDownloadButton > button { transition: background-color 0.15s ease, transform 0.05s ease; }
.stButton > button:active, .stDownloadButton > button:active { transform: scale(0.98); }
[data-testid="stDataFrame"], [data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stSidebar"] hr { margin: 14px 0; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #475569 !important; }
</style>
"""


def main():
    st.set_page_config(page_title="Smart Inventory", page_icon="📦", layout="wide")
    st.markdown(PREMIUM_CSS, unsafe_allow_html=True)
    init_db(DB_PATH)
    token = st.session_state.get("token")
    user = st.session_state.get("user")
    if not token or not user:
        login_page.render(DB_PATH)
        return
    try:
        payload = validate_token(token)
    except Exception as e:
        st.session_state.clear()
        st.error(str(e))
        login_page.render(DB_PATH)
        return
    if payload["user_id"] != user["id"]:
        st.session_state.clear()
        login_page.render(DB_PATH)
        return
    st.sidebar.title("📦 Smart Inventory")
    st.sidebar.write(f"Logged in as **{_escape(user['name'])}**")
    choice = st.sidebar.radio("Navigate", list(PAGES.keys()))
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()
    PAGES[choice].render(DB_PATH, user)


if __name__ == "__main__":
    main()
