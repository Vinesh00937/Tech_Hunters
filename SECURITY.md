# Security Testing — Smart Inventory

Date: 2026-12-08 | Scope: this project only, local Streamlit app.

## What was tested (dynamic probe + pytest)
| # | Attack / check | Before | After |
|---|---|---|---|
| 1 | SQL injection in login (`' OR '1'='1`, `' OR 1=1 --`) | Blocked | Blocked — all queries are parameterised (`?`), no SQL string building |
| 2 | SQL injection in product name (`x'; DROP TABLE products; --`) | Stored as literal, table intact | Same — parameterised INSERT |
| 3 | XSS via user name in dashboard hero banner | **VULN: name was put unescaped into `unsafe_allow_html`** | **Fixed: `html.escape()` in dashboard, sidebar, profile and assistant question** (`utils/security.py`) |
| 4 | JWT forged with the old public fallback secret `dev-secret-change-me` | **VULN: fallback was public in `config.py`, so anyone with the code could forge any user's token when no env secret was set** | **Fixed: no hardcoded fallback. Secret comes from `JWT_SECRET` env or `.env`; otherwise a random 32-byte secret is generated per run. Placeholder values are rejected.** |
| 5 | JWT `alg=none` token | Rejected | Rejected — `algorithms=[HS256]` only |
| 6 | JWT tampered / expired / missing | Rejected | Rejected (existing tests) |
| 7 | Login error tells attacker which field was wrong | No — same message `Invalid email or password` for both | Same |
| 8 | CSV / Excel formula injection (product name `=2+2+cmd...`) | **VULN: raw formula written to CSV** | **Fixed: cells starting with `= + - @` tab/CR are prefixed with `'` in `export_service.py` (`utils/security.py`)** |
| 9 | Cross-user data leak (products, exports, analytics) | No leak | No leak — every query filtered by `owner_id`, tested in `tests/test_ownership.py` and `tests/test_security.py` |
| 10 | Password storage | bcrypt, min 8 chars, never plaintext | Same |
| 11 | `UPDATE products` f-string | Safe — column names come from a fixed allowlist only, values are `?` parameters | Same, documented here |
| 12 | Demo credentials `ahmed@demo.pk / Demo1234` | Fictional demo data only, documented in README | Same — change them before any real use; never use demo passwords for real accounts |

## Permanent tests
`tests/test_security.py` — 8 tests: SQLi login, SQLi product name, JWT
forged with dev secret, JWT alg=none, login-error enumeration, CSV formula
injection, cross-user export leak, HTML escaping. Run with `python -m pytest -q`.

## Known limitations (do not hide them from the jury)
- **No login rate limiting / lockout.** This is a local hackathon app, not
  exposed to the internet. Do not put it on a public server without adding
  rate limiting and a strong `JWT_SECRET` in `.env`.
- **Demo data is public.** Anyone with the zip knows the demo logins.
  They are fictional; real users must register their own accounts.
- **SQLite file is local.** Anyone with the file can read it. Keep
  `inventory.db` out of Git (it is in `.gitignore`) and out of shared zips.
- **JWT secret per run.** Without `JWT_SECRET` set, logins do not survive
  an app restart (random secret). Set it in `.env` for a stable demo:
  copy `.env.example` to `.env` and put a long random value there.

## How to set a secret (PowerShell, one time)
```powershell
Copy-Item .env.example .env
# then open .env in VS Code and replace your-secret-here with a long random value
```
