# StockCheck

Inventory and stockout-forecast app for one small shop. Software Project Training,
NUIST. React 18 / Vite frontend, Django 5.2 / DRF backend, SQLite. Team Python: 3.13.

Repository: https://github.com/vemasalvie/stockcheck

Start with [backend setup](backend/README.md) (API at localhost:8000) and
[frontend setup](frontend/README.md) (UI at localhost:5173). Both servers must
be running for live API integration. Install Python 3.13 and Node.js 24 first.

## Features

- JWT registration, login, logout, own profile and ADMIN user management.
- Products, categories and suppliers: read access for both roles; ADMIN catalog CRUD.
- Product search and filtering, plus 10-record client-side pagination on catalog lists.
- Sale/restock recording and filterable, paginated transaction history.
- Inventory dashboard, stockout forecasting, reorder recommendations and read-only what-if simulation.
- Local SQLite persistence; offline use after dependencies are installed.

## Design and verification

- [D-2 backend design: architecture, ER, activity and 26 API operations](docs/D2_BACKEND_DESIGN.md)
- [API decisions](docs/API_DECISIONS.md)
- [Handoff and executed verification](docs/BACKEND_HANDOFF.md)
- [Tang's backend Q&A](docs/BACKEND_QA.md)

Run `python backend/dev.py init-env` after installing the pinned requirements.
It creates private, ignored local configuration. Never commit .env, keys, local
databases, virtual environments or the private submission README. Demo login is
documented only in the private README packaged with the course ZIP.

Develop on separate branches and merge reviewed PRs into main. Application
changes through PR #25 are recorded at merge commit `9a30e4f`. See
[QA results](docs/test_cases.md) for the tested versions and regression status.
Do not fabricate commits or test results. Keep private submission credentials out of Git.
