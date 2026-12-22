# StockCheck — Test Cases (D-3 working list)

Owner: Alvi (Data + QA). Matches the plan's section 11 (test plan, functional cases, unit results, bug report).
Status: **PASS** / **FAIL** = executed. **Pending** = not run yet. Tester: Vemas Alvieno Dian Saputra.

## Summary (updated 22 Dec 2026, commit `f4b24c5`, Windows 11, Python 3.13.11)
| Suite | Result | Evidence |
|---|---|---|
| Calculation / unit tests (pytest, `backend/tests`) | **30 passed** (16 analytics + 2 contract edges + 12 dashboard) | `docs/unit_test_output.txt` |
| Django API tests | **46 tests OK** | `docs/django_test_output.txt` |
| Real-HTTP check (`backend/verify_backend.py`) | PASS (restart, schema round trip, seed rerun) | `docs/verify_backend_output.txt` |
| Functional cases F01–F28 | **27 PASS, 1 Pending** (F21 needs the final ZIP) | Django test names below |
| Second-laptop fresh clone + backend-only offline check (API, no browser) | PASS | see F21a and NFR07 |
| Frontend browser checks, rounds 1–3 (login, roles, profile, dashboard, catalog) | **30 PASS, 0 FAIL** | see "Frontend checks — browser" |
| Final offline test with the React frontend (browser, chart) | Pending | NFR07, after frontend integration |

F21 (final ZIP installation) stays Pending until the real ZIP is tested; the fresh-clone test is recorded separately as F21a. Transactions and simulator pages are not built yet; their browser checks (T1–T7, S1–S4, P4–P5, L6) stay Pending until those pages are merged.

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

## Contract edge cases — `backend/tests/test_contract_edges.py`
| ID | Case | Expected | Status |
|---|---|---|---|
| C01 | Daily chart with a deactivated product | Its historical sales still count in daily sales | PASS |
| C02 | Product without history, simulated stock 0 | OUT_OF_STOCK | PASS |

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
| ID | Test | Expected | Req | Status | Evidence |
|---|---|---|---|---|---|
| F01 | Register valid user | 201, role USER | FR01 | PASS | test_f01_register_normalizes_email_and_stores_bcrypt |
| F02 | Duplicate email | 400, no account | FR01 | PASS | test_f02_email_duplicate_is_case_insensitive |
| F03 | Correct login | 200, JWT returned | FR02 | PASS | test_f03_login_returns_60_minute_token; manual login |
| F04 | Incorrect password | 401 | FR02 | PASS | test_f04_unknown_email_and_wrong_password_are_401 |
| F05 | Protected route without / with expired token | 401 | FR04 | PASS | test_f05_missing_invalid_and_expired_tokens_are_401 |
| F06 | USER attempts admin action; two staff use mine=true; sale with other user's user_id; disable last admin | 403; each sees own sale only; 400 and stock unchanged; 409 | FR04, FR12, FR17 | PASS | test_f06_staff_cannot_manage_catalog_or_accounts, test_f06_user_id_rejected_and_mine_filters_by_logged_in_user, test_last_active_admin_is_protected |
| F07 | Logout then reuse token | 401 | FR03 | PASS | test_f07_logout_revokes_multiple_tokens |
| F08 | Admin category: create, list, rename, read by ID, delete | 201, listed, new name, 404 after delete | FR06 | PASS | test_f08_category_full_crud |
| F09 | Admin supplier: same steps | 201, listed, new name, 404 after delete | FR07 | PASS | test_f09_supplier_full_crud_and_lead_validation |
| F10 | Admin product: same steps | 201, listed, new name, 404 after delete | FR05 | PASS | test_f10_product_full_crud_and_edit_cannot_change_stock |
| F11 | Delete referenced supplier / category | 409, data intact | FR06, FR07 | PASS | test_f11_referenced_category_and_supplier_are_protected |
| F12 | Search product name / filter category | Matching list only | FR08 | PASS | test_f12_search_and_filters |
| F13 | SALE 10 from 100 | Stock 90, one record | FR09 | PASS | test_f13_sale_and_f15_restock |
| F14 | Oversell | 400, no changes | FR11 | PASS | test_f14_overselling_changes_nothing |
| F15 | RESTOCK 50 | Stock +50, one record | FR10 | PASS | test_f13_sale_and_f15_restock |
| F16 | Zero / negative / non-integer quantity | 400 | FR11 | PASS | test_f16_quantity_must_be_a_positive_json_integer |
| F17 | Simulate lead delay | Shortage updated, real stock unchanged | FR15 | PASS | test_f17_simulate_matches_contract_and_writes_nothing |
| F18 | Restart server | Data retained | NFR04 | PASS | verify_backend.py restart PASS; offline_check.py: stock and history kept after restart |
| F19 | Delete product with history | Deactivated, history kept | FR05 | PASS | test_f19_delete_product_with_history_deactivates |
| F20 | Form submit fails / slow load | Error and loading state, UI recovers | NFR05 | PASS | Browser checks E1, E2 (round 1) and E3 (round 2): error with Retry, "Loading inventory…" with Refresh disabled, data returns; P2 and C4 block invalid input. Re-check on the sale/restock form when that page is built |
| F21 | Follow ZIP README on fresh DB, log in as demo admin | ADMIN, admin actions allowed | NFR01 | Pending | Final ZIP installation not run yet; fresh-clone evidence is in F21a |
| F22 | Register with role ADMIN in body | 400, no account created | FR01 | PASS | test_f22_registration_cannot_set_role_or_status |
| F23 | USER and ADMIN read product by ID; absent ID | 200 with id, name, stock; 404 | FR05 | PASS | test_f23_f24_f25_both_roles_can_read_one_and_missing_returns_404 |
| F24 | USER and ADMIN read category by ID; absent ID | 200; 404 | FR06 | PASS | test_f23_f24_f25_both_roles_can_read_one_and_missing_returns_404 |
| F25 | USER and ADMIN read supplier by ID; absent ID | 200 with lead time; 404 | FR07 | PASS | test_f23_f24_f25_both_roles_can_read_one_and_missing_returns_404 |
| F26 | Staff A edits name, logs out and in; repeat as ADMIN | 200; name kept, role unchanged, stock unchanged | FR18 | PASS | test_f26_name_persists_across_login_for_both_roles |
| F27 | A sends valid name + B's id; then role, email, status separately | 400 each, both profiles unchanged | FR18 | PASS | test_f27_extra_fields_reject_entire_profile_update |
| F28 | Blank name, 81 chars, 80 chars, no token | 400, 400, 200, 401 | FR18 | PASS | test_f28_profile_name_boundaries |
| F21a | Second laptop: fresh Git clone, new venv, backend README steps, log in as demo admin; repeat the API checks with no internet (backend only, no browser) | ADMIN login 200; sale, restock, dashboard, simulator work offline; data kept after restart | NFR01, NFR07 | PASS | Windows 11, Python 3.13.11, commit 0e09346, offline_check.py before/after; test_seed_reads_admin_identity_from_environment, test_f21_seed_final_stocks_are_not_subtracted_twice |

## Frontend checks — browser (checklist: `docs/frontend_test_checklist.md`)

### Round 1: PR #12 layout, login and roles — 22 Dec 2026, commit `78cafb0`
Windows 11, Chrome, Node 24.12.0, fresh `seed_demo` database. Tester: Vemas Alvieno Dian Saputra.

| ID | Check | Result | Status |
|---|---|---|---|
| L1 | Log in as demo ADMIN | Dashboard opens; name and Administrator badge shown | PASS |
| L2 | Wrong password | "Invalid email or password."; stays on login (API 401) | PASS |
| L3 | Register Staff A | Account created (API 201) as shop staff; no role field on the form | PASS |
| L4 | Register the same email again | "An account with this email already exists." under the field (API 400) | PASS |
| L5 | Log out, press Back | Stays on login | PASS |
| L7 | Old token after database reset | Sent to login automatically | PASS |
| D1 | Stat cards | 555 units, ¥23,775.00, 2 need attention | PASS |
| D4 | White T-shirt | Stockout risk, 6.7 days left, 7-day delivery | PASS |
| D5 | Hoodie | Reorder now, 7.5 days left, 7-day delivery | PASS |
| P1 | Change own name | "Display name saved"; header updates (PATCH /api/auth/me 200) | PASS |
| P2 | Blank name | Blocked by the form; nothing saved | PASS |
| P3 | USER account | No Users menu, "Shop staff" badge; /users redirects to the dashboard | PASS |
| E1 | Stop Django, press Refresh | Error message with Retry; page does not go blank | PASS |
| E2 | Start Django, press Retry | Data comes back | PASS |

Minor (not blocking): on a duplicate email the same message also appears in the form error box.
Items not testable in round 1 were covered in rounds 2–3 below, except transactions, simulator, P4–P5, L6 and the NFR07 browser test.

### Round 2: dashboard charts, loading and performance — 22 Dec 2026, commits `85e1452` / `d9bebff`
Windows 11, Chrome DevTools, fresh `seed_demo` database, demo ADMIN. Tester: Vemas Alvieno Dian Saputra.

| ID | Check | Result | Status |
|---|---|---|---|
| D2 | Daily sales chart, 14–20 Dec | 63, 48, 53, 58, 43, 58, 48; "371 units sold" | PASS |
| D3 | Stock health counts | Sufficient 3, Reorder now 1, Stockout risk 1, Out of stock 0, Insufficient data 0 | PASS |
| D6 | Stock vs reorder point chart | White 100/135, Black 150/70, Hoodie 45/54, Tote 200/75, Cap 60/49 | PASS |
| E3 | Refresh on DevTools "Slow 4G" | Refresh button disabled and "Loading inventory…" shown; data returns with no error | PASS |
| T03 | Dashboard timing, 3 reloads, cache disabled, no throttling | DOMContentLoaded 286 / 235 / 253 ms (avg 258); Load 314 / 245 / 264 ms (avg 274); `GET /api/dashboard` 10–27 ms | PASS |
| G1 | Login, dashboard, profile at 1280 × 720 (device mode) | Full layout, nothing overlaps or is cut off, no horizontal scroll | PASS |

Found in this round: "Coming up" days were rounded down (B01, fixed in round 3).

### Round 3: PR #17 catalog and rounding fix — 22 Dec 2026, PR branch, then `main` `f4b24c5`
Windows 11, Chrome, fresh `seed_demo` database. Tester: Vemas Alvieno Dian Saputra.

| ID | Check | Result | Status |
|---|---|---|---|
| R1 | Dashboard "Coming up" (B01 retest) | Cap within 2 days, Black T-shirt within 8, Tote bag within 9; footnote "rounded up" | PASS |
| C1 | Products, Categories, Suppliers lists (ADMIN and USER) | All lists load; USER page says "View your shop's products" | PASS |
| C2 | USER (staff account) | No Add button, no edit/delete icons (view only), no Users menu, "Shop staff" badge | PASS |
| C3 | Create category "test", rename to "rename", delete | "Changes saved." / "Record deleted."; API POST 201, PATCH 200, DELETE 204 | PASS |
| C4 | Supplier with lead time 0 | "Value must be greater than or equal to 1."; nothing saved | PASS |
| C5 | Edit product form | Name, category, supplier, unit cost, buffer days, active editable; no stock field (stock changes only through transactions) | PASS |
| C6 | Delete category "T-shirts" (used by products) | "This record is referenced and cannot be deleted."; nothing deleted | PASS |
| C7 | Delete White T-shirt (has sales history) | "Product deactivated. Transaction history is preserved."; status Inactive (API DELETE 200) | PASS |
| C8 | Search "shirt" | Only White T-shirt and Black T-shirt (`GET /api/products?search=shirt`) | PASS |
| D1 | Dashboard after the colour update | Still 555 units, ¥23,775.00, 2 need attention | PASS |

C5 confirmed from the form and the PR #17 code (`createOnly` initial stock). Database reset with `seed_demo` after C7.

## Quality checks
| ID | Area | Result | Status |
|---|---|---|---|
| NFR01 | Security | Passwords stored as bcrypt hashes; demo password, .env and db not in Git | PASS |
| NFR02 | Access control | All 24 protected operations require a token; F05, F06, F07 pass | PASS |
| NFR03 | Performance | Simulations 15.3–17.1 ms; dashboard page Load avg 274 ms, `GET /api/dashboard` ≤ 27 ms (round 2, T03). Simulator page timing waits for that page | Pending |
| NFR04 | Reliability | Restart keeps data; forced failure rolls back stock and history; foreign keys enforced | PASS |
| NFR05 | Usability | 1280 × 720: login, dashboard, profile PASS (round 2, G1); catalog checked in both roles (round 3). Transactions and simulator pages remain | Pending |
| NFR06 | Code quality | Backend reviewed in PR #3 and PR #4; frontend reviewed in PR #12 and PR #17 (role checks, PATCH-only edits, integer fen conversion, no CDN). Remaining pages pending | Pending |
| NFR07 | Offline use | Backend-only (API) offline check PASS on second laptop: login, sale, restock, dashboard data, simulator, restart. Final frontend offline test (log in, chart, sale, simulation in the browser) not run yet | Pending |
| NFR08 | Error handling | Correct 4xx codes; forced failure returns JSON 500 with no traceback | PASS |
| X01 | Atomic rollback | Stock and history unchanged after forced failure | PASS |

## Bug report
| Bug ID | Related test | Steps to reproduce | Expected vs actual | Severity | Owner | Fix status | Retest |
|---|---|---|---|---|---|---|---|
| B01 | Round 2 dashboard | Fresh seed, open Dashboard, read "Coming up" | Expected Cap within 2 days, Tote within 9 (days rounded up); actual 1 and 8 (rounded down) | Major | Sinkunathan Thanapisit | Retested and closed (PR #17: `Math.ceil`, footnote "rounded up") | PASS (R1) |
| B02 | L4 | Register an email that already exists | Message should appear once; it appears under the field and again in the form error box | Minor | Sinkunathan Thanapisit | Open | — |
| B03 | Setup / E1 | Stop Django, then sign in | Expected a clear "cannot reach the server" message; actual "Request failed (502)" | Minor | Sinkunathan Thanapisit | Open (suggestion) | — |
| B04 | F21 (docs) | Review of test_cases.md in PR #8 | F21 was marked PASS from a fresh clone instead of the final ZIP | Minor | Vemas Alvieno Dian Saputra | Retested and closed (PR #11: F21 Pending, F21a added) | PASS |
