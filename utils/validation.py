"""Shared input validation helpers."""
from datetime import date, datetime


def require_positive_int(value, field="Quantity"):
    if isinstance(value, bool) or not isinstance(value, int):
        # Allow int-like floats from Streamlit number inputs that are whole numbers.
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        else:
            raise ValueError(f"{field} must be a whole number greater than 0.")
    if value <= 0:
        raise ValueError(f"{field} must be greater than 0.")
    return int(value)


def require_nonnegative_int(value, field="Value"):
    if isinstance(value, bool) or not isinstance(value, int):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        else:
            raise ValueError(f"{field} must be a whole number of 0 or more.")
    if value < 0:
        raise ValueError(f"{field} cannot be negative.")
    return int(value)


def require_nonnegative_number(value, field="Price"):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a number of 0 or more.")
    if value < 0:
        raise ValueError(f"{field} cannot be negative.")
    return value


def normalise_date(value, field="Date"):
    """Accept a date/datetime/ISO string, return YYYY-MM-DD string."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            raise ValueError(f"{field} must be a valid date (YYYY-MM-DD).")
    raise ValueError(f"{field} must be a valid date (YYYY-MM-DD).")


def require_text(value, field="Name"):
    if not value or not str(value).strip():
        raise ValueError(f"{field} is required.")
    return str(value).strip()
