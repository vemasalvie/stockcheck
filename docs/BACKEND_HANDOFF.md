# Tang's backend handoff — verified implementation

Date: 21 December 2026. Basis: the supplied SRS D-1, dashboard/simulator PDF and
Tang's latest checklist. This is the backend contribution; it is not a completed
frontend or final course submission.

## Executed checks

Runtime: Windows, Python 3.11.5, Django 5.2.20. Exact application dependency
versions are recorded in backend/requirements.txt from the installed environment.

| Check | Actual result |
|---|---|
| Django system check | PASS, no issues |
| Migration/model comparison | PASS, no changes detected |
| Clean migrations | PASS |
| Django API/security/seed tests | 46 passed |
| Calculation/builders/PDF edge regressions | 30 passed |
| SQLite foreign-key enforcement | PASS, PRAGMA foreign_keys=1 |
| schema.sql export and import into an empty database | PASS |
| Seed snapshot | PASS, 555 units, 36 movements, 2,377,500 fen |
| Repeated seed | Refused without adding/resetting data; PASS |
| Real localhost HTTP | PASS: registration/login, roles, profile, sale/restock, history, simulator/logout |
| Server restart | PASS, stock/history/profile retained and signed session still usable |
| Five sequential simulator HTTP requests | 11.70, 10.01, 11.38, 10.52, 9.01 ms in the recorded run |
| Python 3.13 | NOT YET EXECUTED; CI workflow prepared |
| Second laptop/offline/browser UI performance | NOT YET EXECUTED |

The HTTP timings measure the backend requests locally, not React page-load
performance. The restart test uses a disposable file database and real server
processes. The test database and all test credentials are temporary. Rollback is
also verified by an injected history-insert failure in the Django suite.

## Checklist status

- [x] PR #2 merged into main through the authorized GitHub browser session.
  Merge commit: 2f6aa5b2b1d049b9746d0221ed93707925132348.
- [x] Django project, custom User before first migration, BCryptSHA256,
  email login, 60-minute JWT, token_version logout and live account checks.
- [x] Five domain models, explicit table names, integer fen, PROTECT and migrations.
- [x] Catalog CRUD and filters; atomic conditional stock/history transactions.
- [x] Admin routes /api/admin/users and /api/admin/users/{id}; last-active-admin rule.
- [x] Profile changes only name and rejects all extra fields.
- [x] .env configuration and guarded, environment-based seed_demo without double subtraction.
- [x] Schema export and exact runtime versions.
- [x] Dashboard/Simulator adapters call the merged response builders.
- [x] D-2 backend diagrams, 26 operations, decision record and setup/Q&A documents.
- [x] User's real Git clone and feature/backend branch confirmed; the complete
  backend patch applied against main at the PR #2 merge commit. Checks and the
  46 Django / 30 pure-function tests were rerun from this real clone and passed.
- [ ] Backend changes committed/pushed and reviewed in a PR.
- [ ] Poom/Alvi sign off on the final API document.
- [ ] Python 3.13, second-laptop/offline and final UI checks recorded.
- [ ] Poom assembles React, wireframes, full D-2 and final submission ZIP.
- [ ] Tang rehearses the defense answers in BACKEND_QA.md.

## Provenance and integration corrections

Alvi owns backend/services/analytics.py and the dashboard.py response builders
merged in PR #2, plus the original seed generator/data and tests. Tang's adapters
convert ORM rows to the builders' input shape. analytics.py remains unchanged.

Two builder edge cases were aligned to the supplied PDF and covered by separate
regression tests: daily sales retain historical sales of inactive products, and
incomplete-history simulations return NO_FORECAST even with hypothetical zero
stock. These small integration corrections should be visible in Tang's PR.

The local source folder was originally materialized through GitHub APIs when
shell Git could not resolve github.com. It is not Git history. The patch targets
the exact main merge commit above. Publishing through the connector was denied
with 403; PR #2 was subsequently merged successfully through the user's logged-in
browser. No backend branch/push/PR is claimed until separately verified.

## For Poom and Alvi

Poom can review D2_BACKEND_DESIGN.md and API_DECISIONS.md and use the JSON routes
for React calls. Alvi can rerun the pure tests and Django suite, review the two
edge corrections and incorporate the results into D-3. The backend ZIP is a
handoff package; final project release still depends on frontend/team checks.
