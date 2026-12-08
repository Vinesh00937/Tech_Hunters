"""Small security helpers — kept separate so tests can import them.

- escape_user_text: HTML-escape any user-supplied text before it is put
  into an unsafe_allow_html block (dashboard hero, sidebar, profile).
  Streamlit escapes most widgets by itself, but any f-string inside
  unsafe_allow_html must be escaped by hand.
- sanitise_csv_value: stop CSV / Excel formula injection (OWASP).
  A cell starting with =, +, -, @, tab or carriage-return is prefixed
  with a single quote, so Excel treats it as text, never as a formula.
"""
from html import escape as _escape


def escape_user_text(value) -> str:
    return _escape(str(value), quote=True)


def sanitise_csv_value(value):
    if isinstance(value, str):
        stripped = value.lstrip(" \t\r")
        if stripped[:1] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + value
    return value
