# StockCheck — Test Cases (D-3 working list)

Owner: Alvi (Data + QA). Matches plan section 11.
Status: **PASS** = executed and passed (record date/tester in the test report), **TODO** = not executed yet.

## Unit tests — `backend/tests/test_analytics.py` (pytest, no Django needed)
| ID | Case | Expected | Status |
|---|---|---|---|
| U01 | Demo: 100 stock, 15/day, buffer 2, lead 5 / 8 | ROP 105 / 150, shortage 0 / 20, lasts 6.7 days | PASS |
| U02 | Average daily sales; zero days | 105/7 = 15; ValueError | PASS |
| U03 | Zero demand | days remaining None, shortage 0, NO_FORECAST | PASS |
| U04 | Safety stock fractional | ceil(7.5) = 8 | PASS |
| U05 | Reorder point fractional | rounded up | PASS |
| U06 | Shortage with plenty of stock | 0, never negative | PASS |
| U07 | Risk order and thresholds | 0 stock → OUT_OF_STOCK; no history → NO_FORECAST; 74 → STOCKOUT_RISK; 75 and 105 → REORDER; 106 → SUFFICIENT | PASS |
| U08 | Simulated demand | +20% of 15 = 18; −100% = 0; −101% rejected | PASS |
| U09 | Simulate lead 5 → 8 | shortage 0 → 20, input unchanged | PASS |
| U10 | Inventory value; negative input | 100 × 6000 fen = ¥6,000; ValueError | PASS |
| S01 | Seed: complete 7-day window, never negative, reconciles | true | PASS |
| S02 | Seed matches plan baseline | 555 units, ¥23,775, 2 need attention (White T-shirt STOCKOUT_RISK, Hoodie REORDER) | PASS |

## Functional / integration tests — need Django API (Tang) and React (Poom)
| ID | Case | Expected | Status |
|---|---|---|---|
| F01 | Register valid user | 201, role USER | TODO |
| F02 | Duplicate email | 400/409 | TODO |
| F03 | Correct login | 200, JWT returned | TODO |
| F04 | Incorrect password | 401 | TODO |
| F05 | Protected route without / with expired token | 401 | TODO |
| F06 | USER attempts admin operation | 403 | TODO |
| F07 | Logout then reuse token | 401 | TODO |
| F08 | Admin category CRUD | correct records | TODO |
| F09 | Admin supplier CRUD | correct records | TODO |
| F10 | Admin product CRUD | correct records | TODO |
| F11 | Delete referenced supplier/category | 409, data intact | TODO |
| F12 | Search product name / filter category | matching list | TODO |
| F13 | POST /api/transactions SALE 10 from 100 | stock 90, one record | TODO |
| F14 | Oversell | 400, stock and history unchanged | TODO |
| F15 | RESTOCK 50 | stock +50, one record | TODO |
| F16 | Zero / negative / non-integer quantity | 400 | TODO |
| F17 | POST /api/simulate with lead delay | shortage updated, real stock unchanged | TODO |
| F18 | Restart server | data retained | TODO |
| F19 | Delete product with history | deactivated, history kept | TODO |
| F20 | Form submit fails / slow load (UI) | error and loading state shown, UI recovers | TODO |
| F21 | Fresh DB → migrate → seed_demo → log in as admin@stockcheck.local | ADMIN, admin actions allowed | TODO |
| F22 | Register with "role": "ADMIN" in body | created as USER or rejected | TODO |

## Extra checks
| ID | Case | Expected | Status |
|---|---|---|---|
| X01 | Atomic rollback: force error after stock update | stock and history both unchanged | TODO |
| X02 | Database password column | bcrypt hash, no plaintext | TODO |
| X03 | All pages at 1280px | no broken layout | TODO |
| X04 | /api/dashboard and /api/simulate response time with seed data | under 1 s | TODO |

## Bug log
| ID | Description | Severity | Status | Fix |
|---|---|---|---|---|
| | | | | |
