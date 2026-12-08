# Independent QA Audit — Smart Inventory and Stock Management System
Date: 2026-12-08 | Auditor role: senior independent QA | Scope: SZABIST Hackathon problem, pages 6-9 only
Method: code review of every service/repository/UI page + existing pytest suite + new independent audit script (47 checks, /tmp/audit_inventory.py) + forced-crash transaction tests + live Streamlit smoke test. All tests used isolated temp SQLite DBs, never the demo inventory.db.

## Test Execution Evidence
- `python -m pytest -q` — **35 passed** (33 original + 2 new forced-rollback tests in tests/test_transactions.py)
- `python -m pytest -v` — all 33 original tests passed before fixes; 35 after.
- Independent audit script — **47 passed, 0 failed** (after correcting 1 faulty check in the audit script itself, see Bugs).
- `python -c "import app"` — OK
- Streamlit server — **HTTP 200** on http://127.0.0.1:8504/
- Seed — 2 users, 9 products (Ahmed 5, Sara 4), 5 purchases, 13 sales, 27 stock movements. Re-seeded clean after audit.

## Requirement-wise Results (FR-01 to FR-11)
| ID | Result | Evidence |
|---|---|---|
| FR-01 Register/login/logout | PASS | Duplicate email rejected, short password (<8) + invalid email rejected, wrong password rejected, logout clears session in app.py + profile page |
| FR-02 JWT | PASS | Token has user_id/iat/exp, 2h expiry. Expired, tampered, missing, wrong-secret tokens all rejected. Validated on every Streamlit run in app.py |
| FR-03 Product CRUD | PASS | Create/update/delete, duplicate SKU rejected per owner, negative price/stock rejected, invalid category/supplier rejected. Update now also changes supplier (fixed, see below) |
| FR-04 Category/Supplier | PASS | CRUD, duplicate category per owner rejected, delete-in-use blocked for both |
| FR-05 Purchase stock-in | PASS | +10 stock 20->30, movement PURCHASE recorded, history shown |
| FR-06 Sale stock-out | PASS | -5 stock 30->25, movement SALE recorded. Sale 9,999 rejected, stock unchanged |
| FR-07 Stock calculation | PASS | Maintained current_stock == recomputed SUM(movements) in every check (25, 30, 18 in integration test) |
| FR-08 Low stock | PASS | Boundaries: 10>5 not low, 5=5 low, 3<5 low. Dashboard + Alerts page show them |
| FR-09 Replenishment | PASS | ROP = avg*lead + safety (avg*2). Normal: sold 5/30d, avg 0.17, ROP 1. Zero lead time tested. No-history fallback ROP = min_stock, suggested qty = max(ROP*2-current,0) |
| FR-10 Analytics | PASS | Valuation 25x1000=Rs 25,000, top sellers, slow movers, sales trend, sales by category, supplier performance — all from persisted data |
| FR-11 Multi-user dashboard | PASS | 13 pages (Login + 12 nav). All service calls owner-filtered. See ownership section |
| NFR-04 Reliability | PASS | qty>0, price>=0, valid dates, references owned — all validated in services, not only UI |
| NFR-05 Data integrity | PASS | Purchase/sale = 1 transaction: purchase/sale row + stock update + movement, commit or rollback. Forced-crash tests added |
| NFR-08 Privacy | PASS | User B cannot get/update/delete/purchase/sell/ROP/movements for User A records (PermissionError), and B's lists contain 0 A-owned records. CSV exports use only list_products/list_purchases/list_sales for the logged-in user |

## Ownership / Export — verified explicitly
B blocked on: get, update, delete product; purchase, sale, ROP, movements for A's product; using A's category to create a product. A's product unchanged after B's attempts. A CSV has 1 AUD-001 row (A's), B CSV has 1 row (B's own, stock 5). Same SKU allowed across owners (UNIQUE owner_id, sku) — correct per schema.

## Database Transactions — special attention
- purchase_service and sale_service already used try/except rollback + single commit. Verified by forced crash: monkeypatched movement_repo.create_movement to raise AFTER the purchase/sale row insert. Result: stock unchanged, no purchase/sale row, recompute unchanged. Both cases PASS. These are now permanent tests in tests/test_transactions.py.
- Invalid purchase (bad supplier) and insufficient sale also leave zero partial rows.
- One inconsistency found and fixed: category_service, supplier_service and auth_service used try/finally with no explicit rollback. SQLite closes roll back uncommitted work, so no data loss was observed, but explicit `except: conn.rollback(); raise` was added to all 10 functions for consistency.

## Bugs Found and Fixed
1. **Product edit UI could not change supplier (real gap).** Service supported supplier_id, UI edit form had no supplier field. Fixed: added Supplier dropdown to edit form in ui/products_page.py, pre-selected to current supplier.
2. **Service could not clear a supplier (real gap, found while fixing 1).** update_product used `supplier_id=None` as "not passed", so None was ignored. Fixed: sentinel `_UNSET` default; passing None now clears the supplier. Verified: change to Sup2, then clear to None, both PASS. Existing calls without supplier_id unaffected.
3. **Missing explicit rollback in category/supplier/auth services (consistency).** Fixed as above. No data loss was observed before the fix.
4. **Audit script bug, not app bug.** My first audit check compared B's list to a filtered list incorrectly and reported 1 FAIL. Corrected the check to `all(owner_id != A)` — then 47/47 PASS. The app was correct; the test was wrong. Recorded here so the jury sees it was not hidden.

## Remaining Limitations (do not affect mandatory FRs)
- Reports page: stock movements list is not filtered by the From/To dates (purchases/sales are). Movements show latest 500 for the user.
- No purchase/sale edit or delete in UI (by design: stock history must stay auditable; deleting a purchase would need a compensating movement). Service layer also has no delete for purchases/sales.
- JWT secret fallback in config.py is a dev-only value; production must set JWT_SECRET env var. CI already uses a test-only secret.
- Single-warehouse, single-currency (Rs.), local time zone, no barcode/POS/payment — all per the official Not in Scope list.
- Concurrent writes from two browsers at the exact same second are not load-tested; SQLite single-writer is acceptable for a local hackathon app.

## Final Startup Commands (Windows PowerShell, VS Code)
```powershell
cd <project-folder>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
python -m pytest -q
streamlit run app.py
```
Demo: ahmed@demo.pk / Demo1234, sara@demo.pk / Demo1234
