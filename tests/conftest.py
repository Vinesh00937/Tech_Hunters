"""Isolated temp SQLite DB per test. Never touches inventory.db."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["JWT_SECRET"] = "test-only-secret-for-ci"

from auth.auth_service import register  # noqa: E402
from database import init_db  # noqa: E402
from services import category_service, product_service, supplier_service  # noqa: E402


@pytest.fixture()
def db_path(tmp_path):
    path = str(tmp_path / "test_inventory.db")
    init_db(path)
    return path


@pytest.fixture()
def user_a(db_path):
    return register(db_path, "Ahmed Retail", "ahmed@test.pk", "Demo1234")


@pytest.fixture()
def user_b(db_path):
    return register(db_path, "Sara Store", "sara@test.pk", "Demo1234")


@pytest.fixture()
def setup_a(db_path, user_a):
    """One category, one supplier and one product (stock 20, min 5) for user A."""
    uid = user_a["id"]
    cat = category_service.create_category(db_path, uid, "Electronics")
    sup = supplier_service.create_supplier(db_path, uid, "TechWorld", "0300-1111111")
    prod = product_service.create_product(db_path, uid, "Wireless Mouse", "TST-001", cat["id"], sup["id"], 2500, 20, 5, 3)
    return {"user": user_a, "category": cat, "supplier": sup, "product": prod}
