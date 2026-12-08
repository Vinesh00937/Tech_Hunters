# Theme and Colours — Smart Inventory (Streamlit)

## Why this palette? (market / supervisor / jury)
A retail inventory tool must look trustworthy, not playful. Jury and
supervisor see it on a projector, often in bright light, so the palette
is chosen for contrast first, decoration second.

## Palette (only these colours — no neon, no extra bright colours)
| Use | Colour | Hex | Contrast on white | WCAG AA |
|---|---|---|---|---|
| Primary / headings / main button | Navy | `#0F2440` | 15.6 : 1 | Pass |
| Sidebar (light, like the reference screenshots) | Light grey | `#F8FAFC` with dark text `#0F172A` | 17.9 : 1 | Pass |
| Dashboard banner (green gradient, text on the dark left side) | Teal to green | `#0F766E` to `#22C55E` | white on teal 5.5 : 1 | Pass |
| Bar charts (reference screenshots) | Bright blue | `#2563EB` | charts only, not small text | — |
| Accent / charts / download button / links | Teal | `#0F766E` | 5.5 : 1 | Pass |
| Page background | Light grey-blue | `#F8FAFC` | — | — |
| Card background / border | White / slate border | `#FFFFFF` / `#D9E2EC` | — | — |
| Main text | Near-black navy | `#0F172A` | 17.9 : 1 | Pass |
| Secondary text (labels) | Slate | `#475569` | 7.6 : 1 | Pass |
| Chart 3rd colour | Amber | `#D97706` | use only in charts, never as small text | — |
| Chart 4th colour | Slate | `#64748B` | use only in charts | — |

Old secondary `#64748B` as text was only 4.8 : 1. It is now `#475569`
(7.6 : 1) so labels stay readable on a projector.

## Status colours — always text + colour, never colour alone
| Status | Background | Text | Meaning |
|---|---|---|---|
| CRITICAL | `#FEE2E2` | `#991B1B` (6.8 : 1) | stock = 0 |
| LOW | `#FEF3C7` | `#92400E` (6.4 : 1) | stock <= minimum stock |
| WATCH | `#DBEAFE` | `#1E40AF` (7.2 : 1) | stock <= reorder point |
| OK / success | `#DCFCE7` | `#166534` (6.5 : 1) | healthy |

In the app this is enforced in code: Alerts page shows CRITICAL with
`st.error` (red), LOW with `st.warning` (amber), WATCH with `st.info`
(blue). Before this fix every alert was red, so the jury could not tell
how urgent a row really was.

## Rules for the team
1. Do not add a new colour without a contrast check (aim 4.5 : 1 or more for text).
2. Do not use red / green alone to mean bad / good — always keep the word
   CRITICAL / LOW / WATCH / OK next to it (colour-blind safe).
3. Do not use light grey text, pastel text on white, or bright neon charts.
4. Charts use only `CHART_COLORS` in `app.py`:
   `["#0F2440", "#0F766E", "#D97706", "#64748B"]` — navy, teal, amber, slate.
5. Buttons: main action = navy background + white text, download = teal
   background + white text. Both are readable and match the sidebar.

## Where it lives in code
- `app.py` — `PREMIUM_CSS` (sidebar, cards, metrics, buttons, headings)
  and `CHART_COLORS`.
- `ui/dashboard_page.py`, `ui/analytics_page.py` — Plotly
  `color_discrete_sequence` using the same palette.
- `ui/alerts_page.py` — tier-specific `st.error / st.warning / st.info`.

## Dashboard redesign — 2026-12-08 (screenshot style)
Dashboard and login now match the reference screenshots Vinesh shared:
green gradient hero banner, light sidebar, mint KPI cards (`#EAF6F3`),
blue bar charts (`#2563EB`) for "Stock by category" and
"Top 5 products by stock value". KPI rows are Products / Units in Stock /
Stock Value / Sales Revenue, then Low Stock / Dead Stock.

What was NOT copied from the screenshots: Pharma data (17 medicines,
batch, expiry), "Local AI forecasts", and the word Pharmacy. Those are
out of scope for the hackathon (Not in Scope: advanced AI/ML forecasting,
no medicine/expiry requirement in FR-01 to FR-11). The dashboard keeps
Smart Inventory data only: Ahmed / Sara demo data, 9 products, and the
rule-based assistant (no forecasting).

## Pro Max design — 2026-12-08
No skill named "UI UX Pro Max" exists in the Muse skill catalog — the
closest skill is `form-design`, and its principles were applied here:
one field = one question, clear label + help + placeholder, required
only when the purpose needs it, easy fields first, inline validation
and a success message after every submit. Checked again 2026-12-08
with a fresh skill search: still no "UI UX Pro Max" skill exists, so
there is nothing to download. `form-design` remains the closest skill.

Design system v2 (in `app.py` PREMIUM_CSS):
- Typography: headings 800 / 700 weight, tight letter-spacing, clear hierarchy.
- Inputs: 10px radius, teal focus ring (`0 0 0 3px rgba(15,118,110,0.18)`),
  visible keyboard focus (`outline: 3px solid #0F766E`).
- KPI cards: mint `#EAF6F3`, hover lift (`translateY(-2px)` + shadow).
- Buttons: primary navy, download teal, press feedback (`scale(0.98)`).
- Tables and alerts: 12px radius, consistent spacing.
- Forms updated with help/placeholder: Products (SKU, price, min stock,
  lead time), Purchases (quantity, cost, date), Sales (quantity, price,
  reference — optional), Categories, Suppliers (phone/email/address
  marked optional), Login/Register (password rules shown before submit).

## Design check — 2026-12-08 (correction)
The v2 CSS listed below was documented here but was NOT in `app.py` —
a grep for `translateY` / focus ring / `scale(0.98)` returned 0 matches.
It is now applied for real as design system v3 in `app.py` PREMIUM_CSS
(grep returns 3 matches), and the full test suite was re-run after it.
- Typography: headings 800 / 700 weight, tight letter-spacing.
- Inputs: 10px radius, teal focus ring (`0 0 0 3px rgba(15,118,110,0.18)`),
  visible keyboard focus (`outline: 3px solid #0F766E`).
- KPI cards: mint `#EAF6F3`, hover lift (`translateY(-2px)` + shadow).
- Buttons: primary navy, download teal, press feedback (`scale(0.98)`).
- Tables and alerts: 12px radius. Sidebar divider and caption spacing.
- Palette, white theme, and all page content unchanged — no new colours.
