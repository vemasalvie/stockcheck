# StockCheck — Test Cases (D-3 working list)

Owner: Alvi (Data + QA). Matches the plan's section 11 (test plan, functional cases, unit results, bug report).
Status: **PASS** / **FAIL** = executed (record tester and date in the final report). **Pending** = not run yet.

## Unit tests — `backend/tests/test_analytics.py`
Run: `.\.venv\Scripts\python.exe -m pytest`

| ID | Function and input | Expected | Status |
|---|---|---|---|
| U01 | Average sales, 105 units over 7 days | 15 per day | PASS |
| U02 | Days remaining, stock 100, demand 0 | No forecast (None) | PASS |
| U03 | Safety stock, 2.5 per day, 3 buffer days | 8 whole units | PASS |
| U04 | Reorder point, 15 per day, lead 5, buffer 2 | 105 | PASS |
| U05 | Shortage, stock 100, 15 per day, lead 8 | 20 | PASS |
| U06 | Stock 105, demand 15, lead 5, buffer 2 | REORDER | PASS |
| U07 | Demand 10 with a 20% increase | 12 per day | PASS |
| U08 | Average sales over 0 days | Rejected (ValueError) | PASS |
| U09 | Stock 0; missing history; zero demand | OUT_OF_STOCK; NO_FORECAST; NO_FORECAST | PASS |
| U10 | Stock 74 / 75 / 106 at demand 15, lead 5, buffer 2 | STOCKOUT_RISK / REORDER / SUFFICIENT | PASS |
| U11 | Demand change −100% and −101% | 0; rejected | PASS |
| U12 | Simulate lead 5 → 8 for 100 units at 15/day | Shortage 0 → 20, input unchanged, lasts 6.7 days | PASS |
| U13 | Inventory value 100 × 6000 fen; negative stock | ¥6,000; rejected | PASS |
| S01 | Seed history window | Complete 7 days | PASS |
| S02 | Seed stock reconciles with history | Never negative, ends at current stock | PASS |
| S03 | Seed totals | 555 units, ¥23,775, 2 need attention | PASS |

## Dashboard and simulator logic — `backend/tests/test_dashboard.py`
Checks `services/dashboard.py` against the examples in the API contract document (no Django needed).

| ID | Case | Expected | Status |
|---|---|---|---|
| D01 | History window from seed data | 2026-12-14 to 2026-12-20, 7 days | PASS |
| D02 | Dashboard totals | 555 units, 2,377,500 fen, 2 need attention, status counts 0/0/1/1/3 | PASS |
| D03 | White T-shirt row | Every field equals the contract example | PASS |
| D04 | Daily sales chart data | 63, 48, 53, 58, 43, 58, 48 | PASS |
| D05 | Deactivated product | Left out of list and totals | PASS |
| D06 | Product created inside the window | NO_FORECAST, days_remaining null | PASS |
| D07 | Empty database | Zero totals, empty lists | PASS |
| D08 | Simulate White T-shirt with lead time 8 | Baseline ROP 135 / shortage 5; simulated ROP 150 / shortage 20 | PASS |
| D09 | Simulation with extreme inputs | Input data unchanged | PASS |
| D10 | Demand +20% | Simulated demand 18 per day | PASS |
| D11 | Invalid simulator fields | DRF-format errors; unknown field rejected | PASS |
| D12 | Simulate product without history | NO_FORECAST in both blocks | PASS |

## Functional / integration tests — need Django (Tang) and React (Poom)
| ID | Test | Expected | Req | Status |
|---|---|---|---|---|
| F01 | Register valid user | 201, role USER | FR01 | Pending |
| F02 | Duplicate email | 400, no account | FR01 | Pending |
| F03 | Correct login | 200, JWT returned | FR02 | Pending |
| F04 | Incorrect password | 401 | FR02 | Pending |
| F05 | Protected route without / with expired token | 401 | FR04 | Pending |
| F06 | USER attempts admin action; two staff use mine=true; sale with other user's user_id; disable last admin | 403; each sees own sale only; 400 and stock unchanged; 409 | FR04, FR12, FR17 | Pending |
| F07 | Logout then reuse token | 401 | FR03 | Pending |
| F08 | Admin category: create, list, rename, read by ID, delete | 201, listed, new name, 404 after delete | FR06 | Pending |
| F09 | Admin supplier: same steps | 201, listed, new name, 404 after delete | FR07 | Pending |
| F10 | Admin product: same steps | 201, listed, new name, 404 after delete | FR05 | Pending |
| F11 | Delete referenced supplier / category | 409, data intact | FR06, FR07 | Pending |
| F12 | Search product name / filter category | Matching list only | FR08 | Pending |
| F13 | SALE 10 from 100 | Stock 90, one record | FR09 | Pending |
| F14 | Oversell | 400, no changes | FR11 | Pending |
| F15 | RESTOCK 50 | Stock +50, one record | FR10 | Pending |
| F16 | Zero / negative / non-integer quantity | 400 | FR11 | Pending |
| F17 | Simulate lead delay | Shortage updated, real stock unchanged | FR15 | Pending |
| F18 | Restart server | Data retained | NFR04 | Pending |
| F19 | Delete product with history | Deactivated, history kept | FR05 | Pending |
| F20 | Form submit fails / slow load | Error and loading state, UI recovers | NFR05 | Pending |
| F21 | Follow ZIP README on fresh DB, log in as demo admin | ADMIN, admin actions allowed | NFR01 | Pending |
| F22 | Register with role ADMIN in body | 400, no account created | FR01 | Pending |
| F23 | USER and ADMIN read product by ID; absent ID | 200 with id, name, stock; 404 | FR05 | Pending |
| F24 | USER and ADMIN read category by ID; absent ID | 200; 404 | FR06 | Pending |
| F25 | USER and ADMIN read supplier by ID; absent ID | 200 with lead time; 404 | FR07 | Pending |
| F26 | Staff A edits name, logs out and in; repeat as ADMIN | 200; name kept, role unchanged, stock unchanged | FR18 | Pending |
| F27 | A sends valid name + B's id; then role, email, status separately | 400 each, both profiles unchanged | FR18 | Pending |
| F28 | Blank name, 81 chars, 80 chars, no token | 400, 400, 200, 401 | FR18 | Pending |

## Quality checks
| ID | Check | Status |
|---|---|---|
| NFR01–NFR08 | One row per NFR in the SRS, with the measured result | Pending |

## Bug report
| Bug ID | Related test | Steps to reproduce | Expected vs actual | Severity | Owner | Fix status | Retest |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
