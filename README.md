# Smart Inventory and Stock Management System

Local, multi-user inventory app for retail businesses — SZABIST Larkana Hackathon (problem statement, pages 6–9).

Manage products, categories, suppliers, purchases, sales, stock levels, low-stock alerts, replenishment recommendations and inventory analytics. Python + Streamlit + SQLite.

## Features (FR-01 to FR-11)
- Register / login / logout, bcrypt password hashing, signed JWT (user_id, iat, exp, 2 hours)
- Product, category and supplier CRUD with ownership checks
- Purchases increase stock, sales decrease stock — in one DB transaction with a stock-movement record
- Sales blocked when stock is insufficient; no partial update
- Low-stock alerts (stock <= minimum stock), reorder recommendations, dashboard, analytics, CSV export (own data only)
- Every query is filtered by `owner_id` — User A cannot see or change User B's records

## Premium upgrade (v2)
- Premium dashboard: KPI cards with deltas vs the previous 30 days, period/category/supplier filters, Sales vs Purchases chart, inventory-by-category donut, ABC summary, top sellers, alerts
- ABC classification (Pareto on 90-day sales revenue): A covers 80% of revenue, B next to 95%, C the rest. No sales in 90 days = C.
- Fast / Slow / Dead stock: Fast = avg >= 0.5/day in 30 days. Slow = sold in 90 days, avg < 0.1/day in 30 days, stock > 0. Dead = no sale in 90 days and stock > 0, with capital tied up shown.
- Inventory turnover (90 days) = sales value / current inventory value (no historical snapshots exist, so current value is used as the average — documented). Days of stock = stock / avg daily demand; "—" when demand is 0.
- Profitability is ESTIMATED only: cost = latest purchase unit_cost. If a product was never purchased, cost = unit price, gross profit = 0, margin = 0, flagged `no_cost_data`. Never presented as accounting profit.
- Supplier performance from recorded purchases only: purchases, units, spent, avg unit cost, products supplied, last purchase date. No on-time % — delivery dates are not recorded.
- Low-stock tiers: CRITICAL (stock 0), LOW (stock <= min), WATCH (stock <= ROP), with days-left and urgency order.
- Smart Assistant: a RULE-BASED helper only (no ML, no external API, no new dependency). It answers by keyword intent over your own saved data — low stock, reorder, top sellers, dead stock, valuation, turnover, suppliers, profitability, product lookup. Unknown questions get a safe fallback listing suggested questions; numbers are never invented. It does NOT forecast demand.

## Python 3.14 note
`requirements.txt` now uses minimum versions (`>=`), because exact pins such as `pandas==2.2.3` have no wheel for Python 3.14 and fail to build (metadata-generation-failed). On Python 3.14 install the latest compatible versions:
```powershell
pip install streamlit PyJWT bcrypt pandas plotly pytest
```
On Python 3.11 / 3.12, `pip install -r requirements.txt` works as before.

## Reorder Point (FR-09)
```
Average Daily Demand = total sold in last 30 days / 30
Safety Stock = Average Daily Demand x 2 days
Reorder Point = (Average Daily Demand x Lead Time) + Safety Stock
```
Fallback when there is no demand history in the last 30 days: `Reorder Point = minimum stock`.
Suggested order qty = `max(Reorder Point x 2 - current stock, 0)`.

## Architecture
```
Streamlit UI (app.py, ui/) -> Auth (auth/: bcrypt + PyJWT)
  -> Services (services/) -> Repositories (repositories/)
  -> SQLite (database.py, inventory.db) -> pytest (tests/)
```
UI never touches SQLite directly. Services take the user id only from a validated JWT.

## Setup (Windows, VS Code, PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
streamlit run app.py
```
Open the URL Streamlit prints (usually http://localhost:8501).

Demo accounts (fictional data, created by `python seed.py`):
- `ahmed@demo.pk` / `Demo1234` — Ahmed Retail
- `sara@demo.pk` / `Demo1234` — Sara General Store

`seed.py` is idempotent — running it again does not wipe existing users.

Optional: copy `.env.example` to `.env` and set a strong `JWT_SECRET`.

## Tests & CI
```powershell
python -m pytest -q
```
Tests use an isolated temporary SQLite database per test and a test-only JWT secret; they never touch `inventory.db`. GitHub Actions (`.github/workflows/tests.yml`) runs `pytest` on every push and pull request with Python 3.11.

## Theme and colours
See `THEME.md` for the full palette and contrast numbers. Short version:
navy `#0F2440` (sidebar, headings, main button) + teal `#0F766E`
(accent, charts, download button), white cards on `#F8FAFC` background,
main text `#0F172A`, secondary text `#475569`. All text passes WCAG AA
(4.5:1 or more). Status is always text + colour, never colour alone:
CRITICAL red, LOW amber, WATCH blue, OK green.

## Non-functional requirements (NFR-01 to NFR-08)
NFR-01 Usability, NFR-02 Maintainability (presentation / business logic /
data-access separated), NFR-03 Modularity, NFR-04 Reliability,
NFR-05 Data Integrity (one DB transaction per purchase/sale),
NFR-06 Portability (clean install, see Setup), NFR-07 Traceability
(FR -> module -> test in `ANALYSIS.md`), NFR-08 Privacy (every query
filtered by `owner_id`, enforced in services, not only in the UI).

## CI evidence (what the jury asks for)
- Workflow: `.github/workflows/tests.yml` — runs `pytest` on every push
  and pull request with Python 3.11 and a test-only `JWT_SECRET`.
- After pushing to GitHub, open Actions, take a screenshot of the green
  run and keep it with the presentation.
- Deliberate failing test: `tests/test_deliberate_failure.py` — intentionally
  wrong (`1 + 1 == 3`), marked `xfail(strict=True)`. The suite stays green
  and CI reports it as xfailed, which proves CI catches a wrong expectation.

## Security
See `SECURITY.md` for the full test table. Short version: SQL injection
blocked (parameterised queries), JWT HS256 only with 2-hour expiry and
no hardcoded secret, bcrypt passwords, login errors do not reveal which
field was wrong, CSV formula injection sanitised, user names are HTML-
escaped before any `unsafe_allow_html` block, and every query is filtered
by `owner_id`. New tests: `tests/test_security.py` (8 tests).
Set a stable secret with `.env` — copy `.env.example` to `.env` and
replace `your-secret-here` with a long random value. Without it, logins
do not survive an app restart.

## Design (Pro Max)
See `THEME.md`. Light theme forced (`.streamlit/config.toml`), navy +
teal palette, white Plotly charts, mint KPI cards, green gradient banner,
blue bar charts. Forms follow the form-design skill: one question per
field, help text and placeholders, optional fields marked optional,
inline validation and a success message after submit.

## Project structure
```
app.py  config.py  database.py  seed.py  requirements.txt
auth/         hashing.py, jwt_service.py, auth_service.py
repositories/ user/category/supplier/product/purchase/sale/movement repos
services/     product/category/supplier/purchase/sale/stock/replenishment/analytics
              analytics_engine (ABC, fast/slow/dead, turnover, profitability,
              supplier score, sales vs purchases, low-stock tiers)
              assistant_service (rule-based only), export_service (CSV)
ui/           login, dashboard, products, categories, suppliers, purchases,
              sales, stock, alerts, reorder, analytics, reports, profile,
              assistant_panel (expander on Dashboard)
utils/        validation.py, seed_data.py
tests/        conftest + auth/products/stock/replenishment/ownership/integration
              transactions + analytics_engine + assistant
```

## Out of scope
Cloud deployment, real payment gateways, external supplier APIs, barcode hardware, advanced AI/ML forecasting, mobile apps, ERP.
