# StockCheck Backend Handoff



Updated: 22 December 2026.



## Implementation status



The Django backend and review follow-ups are merged into main

(PRs #3 and #4). Test evidence is merged in PR #5.

The obsolete Tang setup guide was removed in PR #6.



Implemented:

- Custom email-login User model with USER and ADMIN roles.

- BCryptSHA256 passwords and 60-minute JWT authentication.

- token_version checks, logout invalidation and active-account checks.

- Products, categories and suppliers CRUD with role permissions.

- Atomic sale/restock operations and transaction history.

- Profile editing and last-active-admin protection.

- Dashboard and simulator APIs using Alvi's analytics services.

- Guarded demo seeding, migrations and database schema export.

- Backend setup instructions and D-2 backend design documentation.



## Recorded verification



- 46 Django tests passed.

- 30 calculation, response-builder and contract-edge tests passed.

- verify_backend.py passed.

- Fresh clone and new virtual environment on a second Windows 11

  laptop with Python 3.13.11 passed at commit 0e09346.

- Offline API login, sale, restock, dashboard and simulator passed.

- Stock and history persisted after restarting the server.



Saved automated test output is in docs/.

The second-laptop results were reported by Alvi.



These checks cover the backend. They do not establish frontend

usability, browser chart behavior or installation from the final ZIP.



## API integration



See:

- backend/README.md for setup.

- docs/D2_BACKEND_DESIGN.md for diagrams and 26 API operations.

- docs/API_DECISIONS.md for contract decisions.



Integration rules:

- API paths have no trailing slash.

- Protected requests use Authorization: Bearer <access_token>.

- Catalog edits use PATCH.

- Monetary values use integer fen.

- Simulator requests do not save changes.

- Zero stock returns OUT_OF_STOCK even with incomplete history.

- Positive stock with incomplete history returns NO_FORECAST.

- With incomplete history, days_remaining is null.

- Daily sales include historical sales of deactivated products;

  dashboard product rows and inventory totals use active products.



## Remaining team work



- Poom: implement React pages and connect them to the API.

- Tang: support integration, fix reported backend bugs and check

  D-2 documentation against the final implementation.

- Alvi: synchronize the test report and working test-case table

  with the executed evidence.

- Team: complete frontend, usability, timing and offline-chart tests.

- Team: prepare the final ZIP, test installation from that ZIP

  and rehearse the presentation.



Do not package .venv, node_modules, .env or db.sqlite3.

Keep demo credentials in the private submission README only.
