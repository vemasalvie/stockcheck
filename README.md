# StockCheck

Inventory and stockout-forecast app for one small shop. Software Project Training,
NUIST. React 18 / Vite frontend, Django 5.2 / DRF backend, SQLite. Team Python: 3.13.

Start with [backend setup](backend/README.md). The API runs on localhost:8000;
Poom's React app is developed separately. The root Flask starter is retained
legacy code and does not serve the Django API.

- [D-2 backend design: architecture, ER, activity and 26 API operations](docs/D2_BACKEND_DESIGN.md)
- [API decisions](docs/API_DECISIONS.md)
- [Handoff and executed verification](docs/BACKEND_HANDOFF.md)
- [Tang's backend Q&A](docs/BACKEND_QA.md)

Run `python backend/dev.py init-env` after installing the pinned requirements.
It creates private, ignored local configuration. Never commit .env, keys, local
databases, virtual environments or the private submission README. Demo login is
documented only in the private README packaged with the course ZIP.

Work on feature/backend, feature/frontend or feature/analytics and merge reviewed
PRs into main. Do not fabricate commits to satisfy the course requirement.
