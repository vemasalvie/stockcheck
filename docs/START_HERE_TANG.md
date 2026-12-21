# Tang — start here

The backend now follows the latest checklist: /api/admin/users, literal .env,
guarded environment-based seed_demo, exact dependency versions, exported schema
and Django adapters using the merged PR #2 builders.

## Run the backend

Open PowerShell in stockcheck/ and use your existing .venv for local testing:

```powershell
.\.venv\Scripts\python.exe backend\dev.py init-env
.\.venv\Scripts\python.exe backend\dev.py check
.\.venv\Scripts\python.exe backend\dev.py test inventory.tests --verbosity 1
.\.venv\Scripts\python.exe backend\dev.py migrate
.\.venv\Scripts\python.exe backend\dev.py seed_demo
.\.venv\Scripts\python.exe backend\dev.py runserver 127.0.0.1:8000
```

Do not run seed_demo against a nonempty DB: it refuses safely. An existing .env
is kept unchanged. Backend/README.md explains all environment variables and the
team's Python 3.13 requirement. Keep your old source folder as a backup until the
updated real Git clone has passed checks.

## Git handoff

The supplied patch targets main after PR #2 merge commit
2f6aa5b2b1d049b9746d0221ed93707925132348. In a clean real clone:

```powershell
git status --short
git switch -c feature/backend
git apply --check "C:\PATH\TO\stockcheck_backend.patch"
git apply "C:\PATH\TO\stockcheck_backend.patch"
```

Replace the path. If feature/backend already exists, switch to it rather than
recreating or resetting it. If apply --check fails, stop and reconcile the newer
branch instead of forcing it. The folder in this ZIP is a source snapshot, not
Git history. Use the real clone to commit and push actual changes, then open a
reviewable PR targeting main. Alvi's merged history stays intact.

## Reviewable documents

- docs/D2_BACKEND_DESIGN.md — diagrams and all 26 operations.
- docs/API_DECISIONS.md — checked implementation decisions, separate team sign-off.
- docs/BACKEND_HANDOFF.md — exact tests run and remaining work.
- docs/BACKEND_QA.md — explanations for the defense.

This is Tang's backend package. Poom's wireframes, React frontend and final report
are still separate team deliverables. Do not claim full-project release readiness.
