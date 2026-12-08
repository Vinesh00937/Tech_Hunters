# Upgrade Plan — Smart Inventory (Same Project, Premium Level)
Date: 2026-12-08 | Project: Smart Inventory and Stock Management System ONLY
Status: IMPLEMENTED 2026-12-08. Upgrade code is in this zip (analytics_engine, assistant_service, export_service, premium dashboard). Tests: 50 passed + 1 deliberate xfail (see README > CI evidence). v1 FR-01 to FR-11 still intact.

## 0. Scope Guard — what we will NOT do
- No new project, no new concept, no unrelated AI app.
- No cloud, no payment gateway, no POS, no external supplier API, no barcode hardware, no ERP, no mobile app.
- No advanced AI/ML forecasting, no model training, no third-party AI API. Official Not in Scope list is respected.
- All FR-01 to FR-11 stay intact and working. Upgrade is additive: new analytics + new dashboard skin on top of the same services, DB and tests.

## 1. AI Assistant — Investigation Result
Verdict: YES, an optional local assistant CAN be added without violating scope, IF it is honestly labelled and built this way:
- Name in UI: "Smart Assistant — rule-based helper (no ML, no external API)"
- How it works: deterministic keyword + intent matching over persisted SQLite data only. Example intents: low stock, reorder, top sellers, dead stock, valuation, supplier summary, product lookup.
- It NEVER forecasts demand, never trains a model, never calls an external service, never invents numbers. Every answer cites the exact query / numbers it used.
- It is OPTIONAL: a sidebar panel, not a core workflow. If removed, FR-01 to FR-11 still pass.
- Do NOT call rule-based calculations "AI". In the presentation, say: "Rule-based assistant, not ML forecasting."
- Risk if done wrong: jury marks it as scope violation. Mitigation: label + README section + no `openai` / `transformers` dependency.

## 2. Revised Architecture (layered, same base)
```
Streamlit UI (premium theme, custom CSS)
  Dashboard | Analytics | Products | Purchases | Sales | Stock | Alerts | Reorder | Reports | Assistant
        |
Service Layer (existing, unchanged where possible)
  auth, product, category, supplier, purchase, sale, stock, replenishment
  NEW: analytics_engine.py  — ABC, fast/slow/dead, turnover, profitability, supplier score
  NEW: assistant_service.py — rule-based intents only, reads via analytics_engine
  NEW: export_service.py    — CSV builders, owner-filtered
        |
Repository Layer (existing, owner-filtered, parameterized)
        |
SQLite inventory.db (NO schema change needed — all new metrics are derived)
        |
Tests: pytest (existing 35 + new analytics/assistant tests, isolated temp DB)
CI: .github/workflows/tests.yml (unchanged)
```
No DB migration. That is the key time-saver: ABC, turnover, profit are calculations, not new tables.

## 3. Advanced Features — Definitions (documented, jury-defensible)
All periods default to last 90 days for classification, last 30 days for dashboard. All use only persisted purchases/sales.

1. ABC classification (Pareto on sales revenue, 90d):
   Sort products by revenue desc, cumulative %. A = top products covering 80%, B = next to 95%, C = rest to 100%. No sales in 90d = C (unclassified / no revenue) + flagged separately.
2. Fast / Slow / Dead:
   Fast = avg daily demand >= 0.5/day in last 30d (or top quartile by qty).
   Slow = sold in last 90d but avg < 0.1/day in last 30d, stock > 0.
   Dead = no sale in last 90d AND stock > 0. Show capital tied up = stock * unit_price.
3. Inventory valuation + turnover:
   Valuation = SUM(stock * unit_price), by category and by ABC class.
   Turnover (90d) = sales value in 90d / average inventory value. If avg value = 0, show "—".
   Days of stock = current_stock / avg daily demand; if demand = 0, show "— (no demand)".
4. Product profitability (ESTIMATED, labelled as such):
   Cost basis = latest purchase unit_cost for that product. If no purchase ever, cost = unit_price, margin = 0, flagged "no cost data".
   Revenue = SUM(sale qty * sale price). Gross profit = revenue - qty * cost. Margin % = profit / revenue.
   Never present this as accounting profit.
5. Supplier performance (only what data supports):
   Purchases count, units, total spent, avg unit cost, products supplied, last purchase date, purchase frequency. NO invented on-time % — delivery dates are not in the schema.
6. Sales vs Purchases comparison: monthly bars (sales value vs purchase cost), net stock change, by category.
7. Advanced stock movement: filter by product, type (PURCHASE/SALE/OPENING), date range; running balance check (recomputed stock must equal maintained stock).
8. Intelligent low-stock alerts (tiers, not just <= min):
   CRITICAL stock = 0. LOW stock <= min_stock. WATCH stock <= ROP. Plus days-left = stock / avg daily demand, urgency sorted by days-left.
9. Smart replenishment: existing ROP (avg*lead + safety, safety = avg*2, fallback ROP = min_stock). Add urgency rank, days-left, suggested qty, supplier name. No EOQ — ordering/holding costs are not in the data, inventing them would be dishonest.
10. Professional reports: Inventory, Sales, Purchases, ABC, Dead Stock, Profitability CSVs — owner-filtered only, period filter, one click each.
11. Auth/security upgrade (no redesign): keep bcrypt + JWT 2h, add: login attempt message without leaking which field failed (already), session expiry handling, logout on token mismatch, owner check in every new service. No new roles — PDF has no role requirement; inventing Admin/Manager roles would add untested scope.

## 4. UI Design — Premium SaaS Look
- Theme: Streamlit wide layout + custom CSS in app.py: dark navy sidebar, white cards, consistent accent, KPI cards with label / value / delta vs previous 30d.
- Dashboard (first screen, jury sees this): top row 4 KPI cards (Inventory Value, Sales 30d, Low-Stock Count, Dead-Stock Value), second row Sales vs Purchases chart + Inventory by Category donut, third row ABC summary + Top 5 + Alerts table. Global filters: date range (7/30/90d), category, supplier — filters apply to dashboard + analytics.
- Analytics page: tabs — Overview | ABC | Fast/Slow/Dead | Profitability | Suppliers | Turnover. Each tab: 1 chart + 1 table, no empty tab.
- Alerts page: severity badges CRITICAL/LOW/WATCH, days-left column, one-click jump to Reorder.
- Assistant: right-side expander on Dashboard, with 6 suggested questions as buttons (each runs a real query), plus free-text box. Answers show numbers + table, never prose-only.
- No basic CRUD look: tables use Plotly + styled dataframes, status pills, consistent Rs. formatting, empty states with a next action.

## 5. Development Priorities (must not break v1)
P0 — Protect: FR-01 to FR-11, 35 existing tests green, seed data, login works on Python 3.14 (relaxed install: pip install streamlit PyJWT bcrypt pandas plotly pytest — pinned pandas 2.2.3 fails on 3.14, see AUDIT.md).
P1 — Dashboard redesign + analytics_engine (ABC, fast/slow/dead, turnover, valuation).
P2 — Profitability + supplier performance + sales vs purchases.
P3 — Assistant (rule-based) + advanced reports/exports.
P4 — Polish, tests, presentation. Freeze after P4.

## 6. Team Division (3 members, parallel, same repo)
- Member 1 — Analytics Engine Lead: analytics_engine.py, ABC, turnover, profitability, supplier score. Owns definitions + tests.
- Member 2 — Dashboard + UI Lead: premium CSS, dashboard, analytics tabs, alerts/reorder redesign. No service logic changes without Member 1 check.
- Member 3 — Assistant + Reports + QA Lead: assistant_service, export_service, new pytest tests, CI, README + presentation. Owns the freeze check.
Merge every 30 min, never edit another member's service without a quick check.

## 7. Realistic 3-Hour Upgrade Plan (incremental, v1 already runs)
| Time | Work | Owner |
|---|---|---|
| 0:00-0:30 | analytics_engine.py + unit tests for ABC/fast/slow/dead/turnover/profit | M1 + M3 |
| 0:30-1:00 | Premium dashboard: CSS, KPI cards, filters, charts | M2 |
| 1:00-1:30 | Analytics tabs + supplier + sales vs purchases | M1 + M2 |
| 1:30-2:00 | Assistant (rule-based) + advanced CSV reports | M3 |
| 2:00-2:30 | New tests (analytics, assistant, ownership on new endpoints) + fix regressions, pytest must stay green | M3 + all |
| 2:30-2:50 | End-to-end demo run on Python 3.14, seed data, bug fixes only | All |
| 2:50-3:00 | Freeze, zip, GitHub push, CI green, presentation check | M3 |

Freeze rule: after 2:30, no new features, only bug fixes.

## 8. Testing for the Upgrade (new, isolated DB)
- ABC: revenue 80/15/5 boundary, no-sales product = C.
- Fast/slow/dead: 0 sales 90d = dead, recent sale = not dead, capital tied up correct.
- Turnover: zero inventory value handled, days-left with zero demand handled.
- Profitability: with purchase cost vs without purchase cost (flagged), margin math.
- Assistant: each suggested question returns correct numbers from DB, unknown question returns safe fallback (no invented answer), cross-user question returns only own data.
- Regression: all 35 existing tests must still pass; purchase/sale rollback tests unchanged.

## 9. Definition of Done (upgrade)
All FR-01 to FR-11 still pass live, new analytics match hand-calculated values on demo data, assistant labelled rule-based, no ML/external dependency added, pytest green, README updated with new definitions, zip + GitHub ready.
