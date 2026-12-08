"""Security tests — added 2026-12-08 after a security review.

Covers: SQL injection, JWT forgery / alg=none, login-error enumeration,
CSV formula injection, cross-user export leak, and HTML escaping of
user-supplied names. All use isolated temp DBs, never inventory.db.
"""
import jwt as pyjwt
import pytest

from auth.auth_service import login, register
from auth.jwt_service import validate_token
from services import category_service, export_service, product_service, supplier_service
from utils.security import escape_user_text, sanitise_csv_value


def test_sql_injection_login_blocked(db_path, user_a):
    for payload in ["' OR '1'='1", "' OR 1=1 --", "ahmed@test.pk' --"]:
        with pytest.raises(ValueError):
            login(db_path, payload, "anything")


def test_sql_injection_product_name_stored_literal(db_path, setup_a):
    uid = setup_a["user"]["id"]
    evil = "x'; DROP TABLE products; --"
    p = product_service.create_product(
        db_path, uid, evil, "EVIL-1", setup_a["category"]["id"],
        setup_a["supplier"]["id"], 100, 10, 5, 3)
    assert product_service.get_product(db_path, uid, p["id"])["name"] == evil
    # Table still exists and lists products.
    assert len(product_service.list_products(db_path, uid)) >= 1


def test_jwt_forged_with_public_dev_secret_rejected(db_path, user_a):
    # The old public fallback secret must never validate a token again.
    forged = pyjwt.encode(
        {"user_id": user_a["id"]}, "dev-secret-change-me", algorithm="HS256")
    with pytest.raises(ValueError):
        validate_token(forged)


def test_jwt_alg_none_rejected(db_path, user_a):
    token = pyjwt.encode({"user_id": user_a["id"]}, key="", algorithm="none")
    with pytest.raises(ValueError):
        validate_token(token)


def test_login_error_does_not_reveal_which_field_failed(db_path, user_a):
    with pytest.raises(ValueError, match="Invalid email or password"):
        login(db_path, "nobody@test.pk", "Demo1234")
    with pytest.raises(ValueError, match="Invalid email or password"):
        login(db_path, "ahmed@test.pk", "WrongPass123")


def test_csv_formula_injection_sanitised(db_path, setup_a):
    uid = setup_a["user"]["id"]
    product_service.create_product(
        db_path, uid, "=2+2+cmd|' /C calc'!A0", "CSV-1",
        setup_a["category"]["id"], setup_a["supplier"]["id"], 50, 5, 2, 3)
    csv = export_service.inventory_csv(db_path, uid).decode("utf-8")
    assert ",=2+2" not in csv
    assert "'=2+2" in csv
    assert sanitise_csv_value("+cmd") == "'+cmd"
    assert sanitise_csv_value("Normal Name") == "Normal Name"


def test_cross_user_export_no_leak(db_path, setup_a, user_b):
    csv_b = export_service.inventory_csv(db_path, user_b["id"]).decode("utf-8")
    assert "TST-001" not in csv_b  # user A's product SKU


def test_user_name_html_escaped():
    assert escape_user_text("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert escape_user_text("<img src=x onerror=alert(1)>") == "&lt;img src=x onerror=alert(1)&gt;"
