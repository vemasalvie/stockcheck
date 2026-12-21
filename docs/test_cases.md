# StockCheck — QA Test Cases

Owner: Alvi (Analytics + QA). Status: **A** = automated in `tests/`, **P** = planned (needs backend/frontend).

## Analytics (services/analytics.py) — done
| ID | Case | Expected | Status |
|---|---|---|---|
| AN-01 | Proposal example: stock 100, 15/day, buffer 2, lead 5 | reorder point 105, shortage 0 | A |
| AN-02 | Same, lead 8 | reorder point 150, shortage 20 | A |
| AN-03 | Zero demand | days until stockout = None, shortage 0, reorder point 0 | A |
| AN-04 | Fractional reorder point | rounded up | A |
| AN-05 | Negative input / zero days | ValueError | A |
| AN-06 | Status rules | normal / reorder / shortage | A |
| AN-07 | Seed data reconciles | start + restocks − sales = current | A |
| AN-08 | Seed has all 3 scenarios | White T-shirt normal, Black T-shirt reorder, Hoodie shortage | A |

## Stock transactions (backend) — needs Tang's API
| ID | Case | Expected | Status |
|---|---|---|---|
| TX-01 | POST /api/sales valid | stock decreases, SALE row saved | P |
| TX-02 | Overselling (quantity > stock) | 400 error, stock unchanged, no row saved | P |
| TX-03 | Negative or zero quantity | 400 error | P |
| TX-04 | Invalid product ID | 404 error | P |
| TX-05 | POST /api/restocks valid | stock increases, RESTOCK row saved | P |
| TX-06 | Atomic rollback: force an error after the stock update | stock AND transaction both unchanged | P |
| TX-07 | Direct stock edit via PATCH /api/products/<id> | rejected | P |
| TX-08 | Deactivate product with history | active = false, history kept | P |
| TX-09 | Persistence: restart the app | data still there | P |

## Simulation
| ID | Case | Expected | Status |
|---|---|---|---|
| SIM-01 | POST /api/simulate with lead 8 | shortage 20 | P |
| SIM-02 | After simulating, GET /api/products | stock unchanged | P |

## Frontend (manual) — needs Poom's pages
| ID | Case | Expected | Status |
|---|---|---|---|
| UI-01 | Dashboard shows status colours for all 5 products | matches AN-08 | P |
| UI-02 | Sale form with too-large quantity | error message shown, no crash | P |
| UI-03 | Internet disconnected | Bootstrap and Chart.js still load | P |
