# Smart Inventory and Stock Management System — Analysis (SZABIST Larkana Hackathon, Pages 6–9)

## 1. Problem Summary
Retail business manages inventory in spreadsheets/manual records.
Result: inaccurate stock, duplicate records, delayed replenishment, cannot identify fast-moving products.

Solution: Local, multi-user Streamlit + Python + SQLite app to manage products, categories, suppliers, purchases, sales, stock, low-stock alerts, replenishment and analytics.

Out of scope (do NOT build): cloud deployment, real payment gateways, POS terminals, external supplier APIs, barcode hardware, live shipping, advanced AI/ML forecasting, mobile app, ERP / multi-warehouse.

## 2. Requirement Checklist

### Functional Requirements (FR-01 to FR-11)
| ID | Requirement | Must Prove in Demo |
|---|---|---|
| FR-01 | Register, login, logout. Validate input, no duplicate email/username, password hashed, never plaintext | Register 2nd user with same email fails; DB shows hash only |
| FR-02 | JWT after login: claims user_id, iat, exp. Validate signature + expiry on protected ops | Expired / tampered token rejected, no data shown |
| FR-03 | Product CRUD: name, SKU/code, category, price, stock, min_stock_threshold | Create, edit price/stock, delete, duplicate SKU rejected |
| FR-04 | Supplier + Category management, validate references | Cannot create product with other user's / non-existent category/supplier; cannot delete category/supplier in use (or block with clear message) |
| FR-05 | Purchase = stock-in. Valid purchase increases stock | Purchase 20 units -> stock +20, movement record created |
| FR-06 | Sale = stock-out. Prevent sale if insufficient stock | Sale > stock rejected, stock unchanged, no partial update |
| FR-07 | Stock monitoring: current stock from movements / maintained balance | Dashboard stock = opening + purchases - sales |
| FR-08 | Low-stock detection: stock <= min_stock_threshold | Product at threshold shows alert, below shows critical |
| FR-09 | Replenishment: documented reorder point | ROP = avg_daily_demand x lead_time_days + safety_stock; fallback if no history (see §5) |
| FR-10 | Analytics: stock movement, low-stock, product-level, period sales | Dashboard charts + top sellers + slow movers + valuation |
| FR-11 | Multi-user dashboard: Streamlit pages for auth, products, suppliers, purchases, sales, reports. Ownership + role checks in service layer, not only UI | User A cannot see/edit/delete User B records via UI or service call |

### Non-Functional Requirements
- NFR-01 Usability: non-technical retail user can do purchase/sale in <1 min, clear labels, no jargon.
- NFR-02 Maintainability: Streamlit UI in `app.py` / `ui/`, business rules in `services/`, persistence in `repositories/` + `database.py`. UI never touches SQLite directly.
- NFR-03 Modularity: auth, product, purchase, sale, stock, analytics separated.
- NFR-04 Reliability: validate qty >0 integer, price >=0, dates valid, references exist; reject invalid movements safely.
- NFR-05 Data Integrity: purchase/sale + stock update + movement in ONE SQLite transaction. Rollback on failure.
- NFR-06 Portability: clean install: `pip install -r requirements.txt`, `streamlit run app.py`, works on Windows VS Code.
- NFR-07 Traceability: FR -> module -> test (see §3).
- NFR-08 Privacy: every query filtered by `owner_id = current_user_id`. No cross-user leak in lists, search, exports, errors.

Note (corrected 2026-12-08 from the hackathon photos): the PDF DOES list NFR-02 Maintainability — separate presentation, business logic and data-access responsibilities. The earlier note saying it was missing was wrong.

### Mandatory Demo Dataset (PDF Important Note)
At least 2 users, fictional data only:
- User 1: `ahmed@demo.pk` / Ahmed Retail Store — Electronics + Grocery
- User 2: `sara@demo.pk` / Sara General Store — Stationery + Grocery
Each with categories, suppliers, products, purchases, sales, movements. Seed script must be idempotent and must NOT overwrite real user data. Tests must use isolated temp DB, never demo DB.

## 3. Traceability — FR -> Module -> Test
| FR | Module | Key Test |
|---|---|---|
| FR-01 | `auth/auth_service.py`, `auth/hashing.py` | duplicate register fails, wrong password fails, hash verifies |
| FR-02 | `auth/jwt_service.py` | valid token ok; expired, tampered, missing rejected |
| FR-03 | `services/product_service.py`, `repositories/product_repo.py` | CRUD + duplicate SKU + negative price rejected |
| FR-04 | `services/category_service.py`, `services/supplier_service.py` | invalid FK rejected, delete-in-use blocked |
| FR-05 | `services/purchase_service.py` | purchase +20, movement PURCHASE, stock correct |
| FR-06 | `services/sale_service.py` | sale -5, sale > stock rejected + rollback |
| FR-07/08 | `services/stock_service.py` | stock after many in/out, threshold boundary =, <, > |
| FR-09 | `services/replenishment_service.py` | ROP normal, zero lead time, no history fallback |
| FR-10 | `services/analytics_service.py`, `services/analytics_engine.py` | totals, top sellers, slow movers, valuation, ABC, turnover from DB |
| FR-11 | `app.py` + all services | User A cannot access User B record (service-level test) |

## 4. Architecture — Layered

```
Streamlit UI (app.py, pages in ui/)
        |
Auth Layer: hashing (bcrypt) + JWT (PyJWT) + session_state token
        |
Business / Service Layer (services/)
  auth_service | product_service | category_service | supplier_service
  purchase_service | sale_service | stock_service
  replenishment_service | analytics_service
        |
Data Access Layer (repositories/ + db/)
  SQLite, parameterized queries, owner_id filter everywhere
        |
SQLite: inventory.db (WAL off, single file, transactions)
        |
Testing Layer: pytest (tests/unit, tests/integration)
CI: .github/workflows/tests.yml
```

Rules:
1. UI never talks to SQLite directly. Only services.
2. Services never trust UI user_id. They take user_id from validated JWT.
3. Every stock change = 1 DB transaction: update products.current_stock + insert stock_movements + insert purchase/sale row. Commit or rollback all.
4. Stock is BOTH maintained balance (fast dashboard) AND auditable via stock_movements (recompute check in tests).

## 5. Database Schema (SQLite)

```sql
users(id INTEGER PK, name TEXT, email TEXT UNIQUE, password_hash TEXT, created_at TEXT)
categories(id INTEGER PK, owner_id INTEGER FK users, name TEXT UNIQUE per owner, created_at TEXT)
suppliers(id INTEGER PK, owner_id INTEGER FK users, name TEXT, phone TEXT, email TEXT, address TEXT, created_at TEXT)
products(id INTEGER PK, owner_id INTEGER FK users, sku TEXT UNIQUE per owner, name TEXT,
  category_id INTEGER FK categories, supplier_id INTEGER FK suppliers NULL,
  unit_price REAL CHECK(unit_price>=0), current_stock INTEGER CHECK(current_stock>=0),
  min_stock INTEGER CHECK(min_stock>=0), lead_time_days INTEGER DEFAULT 3,
  created_at TEXT, updated_at TEXT)
purchases(id INTEGER PK, owner_id INTEGER FK users, product_id INTEGER FK products,
  supplier_id INTEGER FK suppliers, quantity INTEGER CHECK(quantity>0),
  unit_cost REAL CHECK(unit_cost>=0), purchase_date TEXT, created_at TEXT)
sales(id INTEGER PK, owner_id INTEGER FK users, product_id INTEGER FK products,
  quantity INTEGER CHECK(quantity>0), unit_price REAL CHECK(unit_price>=0),
  sale_date TEXT, reference TEXT, created_at TEXT)
stock_movements(id INTEGER PK, owner_id INTEGER FK users, product_id INTEGER FK products,
  movement_type TEXT CHECK(movement_type IN ('PURCHASE','SALE','OPENING','ADJUSTMENT')),
  quantity_change INTEGER, stock_after INTEGER, reference_id INTEGER, reference_type TEXT,
  created_at TEXT)
```

Ownership rule (documented, enforced consistently): ALL records are user-owned. `owner_id` on every table. No shared products. This is the simplest rule that satisfies FR-11 / NFR-08 and is easy to defend to jury.

Reorder Point (FR-09, documented):
```
avg_daily_demand = total sold in last 30 days / 30
safety_stock = avg_daily_demand * 2   (2 days buffer, documented)
ROP = avg_daily_demand * lead_time_days + safety_stock
If no sales in last 30 days: ROP = min_stock_threshold
Suggest order qty = max(ROP*2 - current_stock, 0)  — simple, explainable, no ML
Status: OK if stock > ROP, REORDER if stock <= ROP, LOW if stock <= min_stock
```

Inventory valuation: SUM(current_stock * unit_price) per product/category.
Slow mover: no sale in last 30 days AND stock > 0.
Top seller: SUM(sales qty) in selected period, top 5.

## 6. UI Pages (Streamlit, single app.py + sidebar nav)
1. Login / Register — tabs, validation errors inline, demo accounts shown.
2. Dashboard — KPIs: total products, stock value, low-stock count, today's sales, sales last 30d. Charts: sales trend, stock by category, low-stock table, top sellers.
3. Products — search/filter/sort by category + stock status, CRUD form, SKU unique, low-stock badge.
4. Categories — CRUD, product count per category.
5. Suppliers — CRUD, purchase count + total spent per supplier (performance summary).
6. Purchases — form (product, supplier, qty, cost, date), history table, stock auto-increases. Filter by date/product.
7. Sales — form (product, qty, price auto-filled, date, ref), history, insufficient-stock error shown, stock auto-decreases.
8. Stock & Alerts — all movements history, low-stock list, reorder suggestions table with suggested qty + supplier.
9. Reports / Analytics — period filter, category sales, valuation, slow movers, CSV download (only own data).

UX: sidebar nav, session_state holds JWT + user, logout clears it, every page checks token first. No dummy buttons — every button does a real DB action.

## 7. Dependencies (minimal, Windows-safe)
```
streamlit==1.40.0
PyJWT==2.10.1
bcrypt==4.3.0
pandas==2.2.3
pytest==8.3.4
```
Plotly is used for charts (see THEME.md for the chart palette). No extra DB driver (sqlite3 stdlib). Python 3.11+; on Python 3.14 use `>=` versions in requirements.txt.
`requirements.txt`, `README.md`, `.env.example` (JWT_SECRET=test-only placeholder, real secret via env var, never committed), `.gitignore` (inventory.db, .env).

## 8. Team Division (3 members, parallel)
- Member 1 — Backend Lead: DB schema + `db/`, auth (hashing/JWT), `repositories/`, seed data. Owns FR-01, FR-02.
- Member 2 — Inventory Core Lead: product/category/supplier + purchase/sale/stock/replenishment services. Owns FR-03 to FR-09. Hardest logic, needs most testing.
- Member 3 — Frontend + QA Lead: Streamlit UI (all pages), dashboard/analytics, CSV export, pytest + CI workflow, README + 5-6 slide presentation. Owns FR-10, FR-11, tests, CI.

All 3: work from same repo structure, no one edits another's service without a quick check, merge every 30 min.

## 9. Realistic 3-Hour Plan
| Time | Work | Owner |
|---|---|---|
| 0:00–0:15 | Setup: repo, venv, requirements, folder structure, DB schema, seed plan | All, M1 leads |
| 0:15–0:45 | Auth: register/login/logout, bcrypt, JWT, session guard | M1 + M3 (UI shell) |
| 0:45–1:20 | Core CRUD: products, categories, suppliers | M2 + M1 |
| 1:20–1:50 | Purchases + Sales + stock transactions + insufficient-stock block | M2 (critical path) |
| 1:50–2:20 | Dashboard, alerts, ROP, analytics, CSV export | M3 + M2 |
| 2:20–2:40 | Tests: unit (hash/JWT/stock/ROP/low-stock) + integration (purchase->sale->stock, cross-user block, rollback) + CI run | M3 + M1 |
| 2:40–2:55 | Demo data (2 users), end-to-end live run, bug fix only, no new features | All |
| 2:55–3:00 | Freeze: zip, GitHub push, CI green screenshot, presentation check | M3 |

Freeze rule: after 2:40, no new features. Only bug fixes.

## 10. Risks & Jury Defence
- JWT in Streamlit: store token in `st.session_state`, validate on every page load, expiry 2 hours.
- Live modification (jury criterion): keep code modular so a jury ask (e.g. change min-stock, add product) can be done live in 2 min.
- Biggest risk: sale/purchase transaction bug -> mitigate with DB transaction + integration test for rollback.
- Presentation (5-6 slides): Problem, Architecture, DB + ROP formula, Demo flow, Tests/CI, What we learned / Next steps.

## 11. Definition of Done
All FR-01–FR-11 working live, 2-user demo data, no fake buttons, `pytest` passes locally, CI workflow present, README run steps verified on clean venv, zip + GitHub link ready.
