# StockCheck backend — Tang

Source of truth: SRS D-1 and dashboard/simulator API contract, 21 December 2026,
plus Tang's latest checklist. Stack: Django 5.2 / DRF / SQLite. React belongs to
Poom. Alvi owns analytics.py and the response builders introduced in PR #2.

## Windows setup

Open PowerShell in the repository root (the folder containing backend/).
The team targets Python 3.13. The recorded local test run used Python 3.11.5;
Python 3.13 and second-laptop verification remain required before final release.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe backend\dev.py init-env
.\.venv\Scripts\python.exe backend\dev.py check
.\.venv\Scripts\python.exe backend\dev.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe backend\dev.py migrate
.\.venv\Scripts\python.exe backend\dev.py seed_demo
.\.venv\Scripts\python.exe backend\dev.py export_schema
.\.venv\Scripts\python.exe backend\dev.py runserver 127.0.0.1:8000
```

For the already-created Python 3.11 test environment, keep using its existing
`.venv\Scripts\python.exe`; do not recreate it while testing. Do not treat that
as completion of the team's Python 3.13 requirement.

`init-env` creates an ignored backend/.env with a random signing key and random
synthetic demo password. It does not print secrets or overwrite an existing .env.
Open .env locally to see your login; never commit or share that file. If the
private course ZIP includes SUBMISSION_README.md, init-env reads its demo login
from that README, while generating a fresh signing key. That private README is
excluded from Git and is the only place a packaged demo login is documented.

On later starts run only runserver. Seed requires DEBUG=True and
ALLOW_DEMO_SEED=1, reads DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD and optional
DEMO_ADMIN_NAME from the environment, and refuses a nonempty database. A rerun
does not duplicate history, reset stock or recreate accounts. No sales are
subtracted twice. The seed products predate the seven-day history window.

## Environment format

backend/.env uses literal KEY=VALUE lines. Blank lines and full-line # comments
are ignored; matching outer quotes are allowed. There is no interpolation,
shell execution or escape processing. Process environment values take priority.
See backend/.env.example for variable names; it contains no actual credentials.

## Tests and evidence

```powershell
.\.venv\Scripts\python.exe backend\dev.py test inventory.tests --verbosity 2
.\.venv\Scripts\python.exe backend\verify_backend.py
```

The first command creates a temporary Django test database. The second migrates
and seeds a separate disposable DB, exercises real localhost HTTP, verifies a
sale/restock, checks simulator timings, restarts the server and verifies persisted
stock/history/profile data. It also imports the exported SQL into an empty DB.
Neither command modifies your demo database or prints credentials/tokens.

Alvi's pure tests and the two added PDF edge regressions run with pytest from
backend/: `python -m pytest tests/ -q`. Install pytest separately as a development
dependency; the application requirements file records exact installed runtime
versions. Test evidence and pending checks are in docs/BACKEND_HANDOFF.md.

## API conventions

- Base URL: http://127.0.0.1:8000/api; no trailing slash.
- JSON only. Protected calls use Authorization: Bearer followed by the JWT.
- POST /api/auth/register: name, email, password; creates USER, rejects role.
- POST /api/auth/login: email, password; returns token, expires_in=3600 and user.
- POST /api/auth/logout: empty body; revokes all older account tokens.
- GET /api/auth/me and PATCH /api/auth/me: only name is writable.
- Catalog: products, categories, suppliers. Both roles read; ADMIN mutates.
- Admin: GET /api/admin/users, PATCH /api/admin/users/{id} with role/is_active.
- POST /api/transactions: product_id, type SALE/RESTOCK, positive integer
  quantity, transaction_date YYYY-MM-DD. Never send user_id.
- GET /api/transactions: product_id and mine=true filters; newest first.
- GET /api/dashboard and POST /api/simulate follow Alvi's PDF response fields.
- Money is integer fen, lists are unpaginated arrays, catalog edits use PATCH.

The complete 26 method/path operations, schemas and examples are in
docs/D2_BACKEND_DESIGN.md. Implementation decisions are ticked in
docs/API_DECISIONS.md. React should proxy /api to localhost:8000 through Vite.

## Data and transaction design

There are five domain tables plus Django infrastructure tables. Foreign keys are
enabled by Django's SQLite connection and checked in tests/export_schema. All
four domain foreign keys use PROTECT. Stock changes only through an atomic
conditional UPDATE and history INSERT after initial product creation.
SQLite IMMEDIATE transactions serialize writes; SELECT FOR UPDATE is not used
as a substitute for unsupported SQLite row locks. Unexpected API exceptions
produce a generic JSON error. Role checks use the database, not client role data.

## Handoff limits

This is a backend contribution, not Poom's complete final frontend/report ZIP.
Poom still supplies wireframes, profile dialog, React pages and final D-2 layout.
Python 3.13, offline second-laptop behavior and browser-page performance must be
recorded separately. Tang's Q&A preparation is in docs/BACKEND_QA.md.
