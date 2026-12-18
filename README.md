# StockCheck

Inventory and stockout-forecast web app for a small clothing shop.
Software Project Training, NUIST — 3 members, Flask + SQLite + Bootstrap + Chart.js.

## Team Python version
**Python 3.13** — everyone uses the same version.

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/OWNER/stockcheck.git
cd stockcheck
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If pip is slow on campus, add `-i https://pypi.tuna.tsinghua.edu.cn/simple`.

In VS Code: Ctrl+Shift+P → **Python: Select Interpreter** → pick `.venv`.

## Run

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --debug
```

Open http://127.0.0.1:5000/

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Branches
- `main` — stable, only merge via pull request
- `feature/frontend`, `feature/backend`, `feature/analytics` — working branches

## Folders
| Folder | Contents |
|---|---|
| `services/` | inventory, analytics, simulation logic |
| `templates/` | HTML pages |
| `static/` | CSS, JS, `vendor/` (local Bootstrap + Chart.js) |
| `data/` | synthetic seed data |
| `instance/` | local SQLite database (not committed) |
| `tests/` | pytest tests |
| `docs/` | UML, API contract, test records |
