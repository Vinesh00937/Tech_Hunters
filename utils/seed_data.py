"""Fictional demo data for 2 users. Idempotent: existing users are skipped entirely."""
from datetime import date, timedelta

from auth.auth_service import register
from database import get_connection, init_db
from repositories import user_repo
from services import category_service, product_service, purchase_service, sale_service, supplier_service

DEMO_USERS = [
    {"name": "Ahmed Retail", "email": "ahmed@demo.pk", "password": "Demo1234"},
    {"name": "Sara General Store", "email": "sara@demo.pk", "password": "Demo1234"},
]


def _d(days_ago):
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _seed_user(db_path, user, categories, suppliers, products):
    conn = get_connection(db_path)
    try:
        existing = user_repo.get_user_by_email(conn, user["email"])
    finally:
        conn.close()
    if existing:
        return existing["id"]
    created = register(db_path, user["name"], user["email"], user["password"])
    uid = created["id"]
    cat_ids = {name: category_service.create_category(db_path, uid, name)["id"] for name in categories}
    sup_ids = {}
    for s in suppliers:
        sup_ids[s["name"]] = supplier_service.create_supplier(db_path, uid, s["name"], s.get("phone", ""), s.get("email", ""), s.get("address", ""))["id"]
    prod_ids = {}
    for p in products:
        prod = product_service.create_product(
            db_path, uid, p["name"], p["sku"], cat_ids[p["category"]],
            sup_ids.get(p["supplier"]), p["price"], p.get("opening", 0), p.get("min_stock", 5), p.get("lead", 3),
        )
        prod_ids[p["sku"]] = prod["id"]
        for pur in p.get("purchases", []):
            purchase_service.create_purchase(db_path, uid, prod["id"], sup_ids[p["supplier"]], pur["qty"], pur["cost"], _d(pur["days_ago"]))
        for sal in p.get("sales", []):
            sale_service.create_sale(db_path, uid, prod["id"], sal["qty"], p["price"], _d(sal["days_ago"]), sal.get("ref", ""))
    return uid


def seed_demo_data(db_path):
    init_db(db_path)
    _seed_user(db_path, DEMO_USERS[0],
        categories=["Electronics", "Grocery"],
        suppliers=[
            {"name": "TechWorld Suppliers", "phone": "0300-1111111", "email": "sales@techworld.example", "address": "Larkana"},
            {"name": "Fresh Foods Ltd", "phone": "0300-2222222", "email": "orders@freshfoods.example", "address": "Larkana"},
        ],
        products=[
            {"name": "Wireless Mouse", "sku": "AHM-001", "category": "Electronics", "supplier": "TechWorld Suppliers", "price": 2500, "opening": 20, "min_stock": 5, "lead": 3,
             "purchases": [{"qty": 20, "cost": 1800, "days_ago": 20}], "sales": [{"qty": 5, "days_ago": 2, "ref": "INV-101"}, {"qty": 4, "days_ago": 5, "ref": "INV-102"}, {"qty": 3, "days_ago": 12, "ref": "INV-103"}]},
            {"name": "USB-C Cable", "sku": "AHM-002", "category": "Electronics", "supplier": "TechWorld Suppliers", "price": 1200, "opening": 30, "min_stock": 10, "lead": 3,
             "purchases": [{"qty": 10, "cost": 800, "days_ago": 15}], "sales": [{"qty": 6, "days_ago": 1, "ref": "INV-104"}, {"qty": 5, "days_ago": 8, "ref": "INV-105"}]},
            {"name": "Basmati Rice 1kg", "sku": "AHM-003", "category": "Grocery", "supplier": "Fresh Foods Ltd", "price": 450, "opening": 50, "min_stock": 15, "lead": 5,
             "purchases": [{"qty": 40, "cost": 380, "days_ago": 10}], "sales": [{"qty": 10, "days_ago": 3, "ref": "INV-106"}, {"qty": 8, "days_ago": 9, "ref": "INV-107"}]},
            {"name": "Cooking Oil 1L", "sku": "AHM-004", "category": "Grocery", "supplier": "Fresh Foods Ltd", "price": 650, "opening": 8, "min_stock": 10, "lead": 5,
             "purchases": [], "sales": [{"qty": 2, "days_ago": 4, "ref": "INV-108"}]},
            {"name": "LED Bulb 12W", "sku": "AHM-005", "category": "Electronics", "supplier": "TechWorld Suppliers", "price": 350, "opening": 25, "min_stock": 5, "lead": 3,
             "purchases": [], "sales": []},  # slow mover: no sales in 30 days
        ])
    _seed_user(db_path, DEMO_USERS[1],
        categories=["Stationery", "Grocery"],
        suppliers=[
            {"name": "Office Hub", "phone": "0300-3333333", "email": "hello@officehub.example", "address": "Larkana"},
            {"name": "Daily Needs Traders", "phone": "0300-4444444", "email": "info@dailyneeds.example", "address": "Larkana"},
        ],
        products=[
            {"name": "Notebook A4", "sku": "SAR-001", "category": "Stationery", "supplier": "Office Hub", "price": 300, "opening": 40, "min_stock": 10, "lead": 4,
             "purchases": [{"qty": 20, "cost": 200, "days_ago": 18}], "sales": [{"qty": 8, "days_ago": 2, "ref": "INV-201"}, {"qty": 7, "days_ago": 6, "ref": "INV-202"}]},
            {"name": "Ball Pen Blue", "sku": "SAR-002", "category": "Stationery", "supplier": "Office Hub", "price": 50, "opening": 100, "min_stock": 20, "lead": 4,
             "purchases": [{"qty": 50, "cost": 30, "days_ago": 12}], "sales": [{"qty": 20, "days_ago": 1, "ref": "INV-203"}, {"qty": 15, "days_ago": 7, "ref": "INV-204"}]},
            {"name": "Sugar 1kg", "sku": "SAR-003", "category": "Grocery", "supplier": "Daily Needs Traders", "price": 180, "opening": 12, "min_stock": 15, "lead": 5,
             "purchases": [], "sales": [{"qty": 5, "days_ago": 3, "ref": "INV-205"}]},
            {"name": "Geometry Box", "sku": "SAR-004", "category": "Stationery", "supplier": "Office Hub", "price": 450, "opening": 15, "min_stock": 5, "lead": 4,
             "purchases": [], "sales": []},  # slow mover
        ])
