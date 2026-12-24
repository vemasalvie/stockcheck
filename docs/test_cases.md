# StockCheck — Test Cases (D-3 working list)

Owner: Alvi (Data + QA). Matches the plan's section 11 (test plan, functional cases, unit results, bug report).
Status: **PASS** / **FAIL** = executed. **Pending** = not run yet. Tester: Vemas Alvieno Dian Saputra.

## Summary (updated 22 Dec 2026, commit `f8e8964`, Windows 11, Python 3.13.11)
| Suite | Result | Evidence |
|---|---|---|
| Calculation / unit tests (pytest, `backend/tests`) | **30 passed** (16 analytics + 2 contract edges + 12 dashboard) | `docs/unit_test_output.txt` |
| Django API tests | **46 tests OK** | `docs/django_test_output.txt` |
| Real-HTTP check (`backend/verify_backend.py`) | PASS (restart, schema round trip, seed rerun) | `docs/verify_backend_output.txt` |
| Functional cases F01–F28 | **28 PASS** | Django test names below; F21 from the final ZIP |
| Second-laptop fresh clone + backend-only offline check (API, no browser) | PASS | see F21a and NFR07 |
| Frontend browser checks, rounds 1–4 (login, roles, profile, dashboard, catalog, transactions, simulator, users) | **46 PASS**; the one failure (T6, bug B05) was fixed and passed on retest (R5) | see "Frontend checks — browser" |
| Final ZIP install on a second laptop + offline test with the React frontend (browser, chart) | PASS | see "Final ZIP install and offline test" (Z1–Z7) |

F21 was run from the final submission ZIP on a second laptop; the earlier fresh-clone test stays recorded as F21a. All pages are built (PR #19). B05 and B06 were fixed in PR #21 and retested. The ZIP test found three missing setup notes in the submission README (B07), which were added before the ZIP was rebuilt. All eight quality checks NFR01–NFR08 passed on the recorded test versions. These results are historical; PR #25 pagination regression and final-release verification are tracked separately below.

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
| F21 | Follow ZIP README on fresh DB, log in as demo admin | ADMIN, admin actions allowed | NFR01 | PASS | Final ZIP (`main` `f8e8964`) on a second laptop, tester Sinkunathan Thanapisit: dashboard 555 units / ¥23,775.00 / 2, Administrator badge (Z1, Z2) |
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
Items not testable in round 1 were covered in rounds 2–4 below, except the NFR07 browser test, which runs from the final ZIP.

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

### Round 4: PR #19 transactions, simulator, users and bug retests — 22 Dec 2026, `main` `26d7274`
Windows 11, Chrome, fresh `seed_demo` database. Tester: Vemas Alvieno Dian Saputra.

| ID | Check | Result | Status |
|---|---|---|---|
| S1 | Simulator, White T-shirt, blank fields | 15 units/day, 6.7 days, lead-time demand 105, safety stock 30, reorder point 135, shortage 5, Stockout risk | PASS |
| S2 | Demand change +20% | Simulated 18 units/day, 5.6 days, reorder point 162, shortage 26 | PASS |
| S3 | Lead time 8 | Simulated reorder point 150, shortage 20 | PASS |
| S4 | Products after simulations | All stocks unchanged (White T-shirt 100); page says "No inventory records were changed" | PASS |
| T1 | Restock White T-shirt 5 | "Restock recorded successfully."; stock 100 → 105; history row +5 | PASS |
| T2 | Sale White T-shirt 3 | "Sale recorded successfully."; stock falls by 3 per sale | PASS |
| T3 | Sale Hoodie 1000 (stock 45) | "Quantity would take stock outside the permitted range."; Record button disabled; stock stays 45 | PASS |
| T4 | History filter: Hoodie | 7 rows, 14–20 Dec, Hoodie only | PASS |
| T5 | USER (Staff D): sell 1 Cap, tick "My transactions only" | Sale works (Cap 60 → 59); 1 row, recorded by Staff D; no Users menu | PASS |
| T6 | Fast double click on Record sale | Two identical sales saved (stock fell by 6 instead of 3) | **FAIL** (B05) |
| P4 | ADMIN blocks Staff D, then Staff D signs in | Status "Blocked"; sign-in refused ("Invalid email or password.") | PASS |
| P5 | Block or demote the only admin | "The last active administrator cannot be demoted or blocked." | PASS |
| R2 | B02 retest: register an existing email | "An account with this email already exists." shown once | PASS |
| R3 | B03 retest: stop Django, sign in | "Can't reach the server. Is the backend running?" | PASS |
| G2 | Transactions and simulator at 1280 × 720 | Full layout, no sideways scroll | PASS |

Found in this round: B05 (double click) and B06 (other pages still show "Request failed (502)" when the backend stops). Database reset with `seed_demo` after this round.

### Retest: PR #21 fixes for B05 and B06 — 22 Dec 2026, `main` `2a342a4`
Windows 11, Chrome, fresh `seed_demo` database. Tester: Vemas Alvieno Dian Saputra.

| ID | Check | Result | Status |
|---|---|---|---|
| R5 | B05 retest: double-click "Record sale" (Cap, 1) | One sale saved; Cap 60 → 59; one new history row | PASS |
| R6 | B06 retest: on Users, stop Django, repeat the action | No "Request failed (502)"; app returns to sign-in, which shows "Can't reach the server. Is the backend running?" | PASS |

### Final ZIP install and offline test — 22 Dec 2026, ZIP from `main` `f8e8964`
ZIP `202353080184_202353080140_202353080149_StockCheck_Inventory.zip`, unzipped into a new folder with no old `.venv` or `node_modules`; setup by `SUBMISSION_README.md` sections 3 and 4 with internet on. Offline part: airplane mode on, both servers stopped and started again, then the browser checks. Windows 11, Chrome.
- Second laptop: Sinkunathan Thanapisit (Z1–Z6).
- Offline repeat with airplane mode visible in the taskbar: Vemas Alvieno Dian Saputra, also from the ZIP in a new folder (Z7).

| ID | Check | Result | Status |
|---|---|---|---|
| Z1 | Install from the ZIP (new venv, `pip install`, `init-env`, `migrate`, `seed_demo`, `npm ci`), open the app | Login page loads at `localhost:5173` | PASS |
| Z2 | F21: sign in as the demo admin from the README | Dashboard: 555 units, ¥23,775.00, 2 need attention, 371 units sold (14–20 Dec), Administrator badge | PASS |
| Z3 | Offline: sign in after restarting both servers | Sign-in works with no internet | PASS |
| Z4 | Offline: dashboard charts, font and icons | All charts drawn; Manrope font and icons load from the local build, no CDN | PASS |
| Z5 | Offline: record a sale (Cap, 1) | "Sale recorded successfully"; Cap 60 → 59; 37 records | PASS |
| Z6 | Offline: simulator, White T-shirt, blank fields | Results shown: 10.57/day, ROP 96, "Simulation only" note | PASS |
| Z7 | Offline repeat (airplane mode visible): sign in, chart, sale, simulation | Same results as Z3–Z6 | PASS |

Note on Z6: the 7-day window ends on the latest transaction date (`services/dashboard.py`, `history_window`). The sale in Z5 was dated 22 Dec, so the window moved to 16–22 Dec. White T-shirt demand became 74 ÷ 7 = 10.57/day and ROP 74 + 22 = 96, instead of 15/day and ROP 135 on the untouched seed. This is the designed behaviour, not a bug.

Found in this round: B07 (README setup notes missing).

### NFR03 page load: all logged-in pages, 5 reloads each — 24 Dec 2026, `main` `bca53f6`
Procedure from the SRS (NFR03): demo laptop, seeded data, logged in as the demo admin, Chrome DevTools Network tab with Disable cache ticked and No throttling. Each page was opened, then reloaded with F5 five times; the value recorded is **Finish** (all requests done, including the API data). Tester: Vemas Alvieno Dian Saputra.

| ID | Page | Finish, 5 reloads (ms) | Slowest | Average | Status |
|---|---|---|---|---|---|
| P1 | Dashboard | 387, 317, 294, 285, 287 | 387 ms | 314 ms | PASS |
| P2 | Products | 286, 283, 267, 277, 276 | 286 ms | 278 ms | PASS |
| P3 | Categories | 269, 265, 247, 255, 255 | 269 ms | 258 ms | PASS |
| P4 | Suppliers | 273, 267, 310, 317, 292 | 317 ms | 292 ms | PASS |
| P5 | Transactions | 290, 259, 265, 267, 299 | 299 ms | 276 ms | PASS |
| P6 | What-if simulator | 288, 269, 267, 256, 258 | 288 ms | 268 ms | PASS |
| P7 | My profile | 246, 251, 241, 227, 235 | 251 ms | 240 ms | PASS |
| P8 | Users | 301, 248, 269, 263, 261 | 301 ms | 268 ms | PASS |

All 40 reloads finished in under 2 s (slowest 387 ms, average 274 ms). Together with the five timed simulation requests (15.3–17.1 ms, `docs/verify_backend_output.txt`), this covers the whole NFR03 procedure. The earlier 3-reload measurements on 22 Dec (dashboard Load avg 274 ms, simulator Load avg 542 ms) are kept as supporting evidence.

## Quality checks
| ID | Area | Result | Status |
|---|---|---|---|
| NFR01 | Security | Passwords stored as bcrypt hashes; demo password, .env and db not in Git | PASS |
| NFR02 | Access control | All 24 protected operations require a token; F05, F06, F07 pass | PASS |
| NFR03 | Performance | Simulations 15.3–17.1 ms; dashboard page Load avg 274 ms, `GET /api/dashboard` ≤ 27 ms (round 2, T03); simulator results appear at once in the browser (round 4); SRS procedure on 24 Dec (P1–P8 below): all 8 logged-in pages, 5 reloads each, slowest page 387 ms, average 274 ms (< 2 s) | PASS |
| NFR04 | Reliability | Restart keeps data; forced failure rolls back stock and history; foreign keys enforced | PASS |
| NFR05 | Usability | 1280 × 720: every page fits with no sideways scroll (rounds 2 and 4, G1, G2); both roles checked; loading and error states shown (E1–E3, R3) | PASS |
| NFR06 | Code quality | Backend reviewed in PR #3 and PR #4; frontend reviewed in PR #12, #17 and #19 (role checks, PATCH-only edits, integer fen conversion, no `user_id` sent, no CDN). Review found B05 | PASS |
| NFR07 | Offline use | Backend-only (API) offline check PASS on second laptop (F21a). Final ZIP with the React frontend, airplane mode, servers restarted: login, charts with local font and icons, sale and simulation all work (Z3–Z7) | PASS |
| NFR08 | Error handling | Correct 4xx codes; forced failure returns JSON 500 with no traceback | PASS |
| X01 | Atomic rollback | Stock and history unchanged after forced failure | PASS |

## Bug report
| Bug ID | Related test | Steps to reproduce | Expected vs actual | Severity | Owner | Fix status | Retest |
|---|---|---|---|---|---|---|---|
| B01 | Round 2 dashboard | Fresh seed, open Dashboard, read "Coming up" | Expected Cap within 2 days, Tote within 9 (days rounded up); actual 1 and 8 (rounded down) | Major | Sinkunathan Thanapisit | Retested and closed (PR #17: `Math.ceil`, footnote "rounded up") | PASS (R1) |
| B02 | L4 | Register an email that already exists | Message should appear once; it appears under the field and again in the form error box | Minor | Sinkunathan Thanapisit | Retested and closed (PR #19) | PASS (R2) |
| B03 | Setup / E1 | Stop Django, then sign in | Expected a clear "cannot reach the server" message; actual "Request failed (502)" | Minor | Sinkunathan Thanapisit | Retested and closed (PR #19) | PASS (R3) |
| B04 | F21 (docs) | Review of test_cases.md in PR #8 | F21 was marked PASS from a fresh clone instead of the final ZIP | Minor | Vemas Alvieno Dian Saputra | Retested and closed (PR #11: F21 Pending, F21a added) | PASS |
| B05 | T6 | Transactions: choose a product and quantity, double-click "Record sale" quickly | Expected one sale; actual two identical sales and stock reduced twice. The `busy` check takes effect only after re-render | Major | Sinkunathan Thanapisit | Retested and closed (PR #21: `useRef` guard) | PASS (R5) |
| B06 | Round 4 | Open Users (or another page), stop Django, use the page | Expected "Can't reach the server. Is the backend running?"; actual "Request failed (502)" under the header | Minor | Sinkunathan Thanapisit | Retested and closed (PR #21: shared error message) | PASS (R6) |
| B07 | Z1 | Unzip the ZIP, open the outer folder in VS Code, follow README sections 3 and 4 | Expected the setup to work as written; actual: commands ran one folder too high (project is in `StockCheck`), `npm` was blocked by the PowerShell script policy, and pasting all lines at once kept running after the first error | Minor | Vemas Alvieno Dian Saputra | Fixed: README now says to `cd StockCheck`, to use `npm.cmd` when scripts are disabled, and to run one line at a time; ZIP rebuilt | PASS (README checked; setup worked with these steps in Z1) |

## Pagination regression — PR #25 (merge commit `9a30e4f`)

The shared client-side pagination component was added to Catalog and Transaction History. Existing results are preserved for their tested commits. Executed 24 Dec 2026 against application commit `9a30e4f`. Independent automated browser verification used headless Chromium/Playwright on Linux with a disposable seeded database; Poom supplied the Windows terminal build/test results below.

| ID | Steps | Expected | Actual / evidence | Status |
|---|---|---|---|---|
| PG01 | On a disposable demo DB, open Products with at least 11 records; navigate directly and with Previous/Next. | 10 records on first page; remaining records on last; correct ranges and disabled boundary controls. | 11 products: 10 + 1; navigation and both boundaries correct. | PASS |
| PG02 | Create enough temporary categories and suppliers for two pages each. Repeat as ADMIN and USER. | Both lists paginate; existing ADMIN-only mutations remain unavailable to USER. | 11 categories and 11 suppliers; ADMIN and USER pagination verified; USER mutation controls unavailable. | PASS |
| PG03 | On Transaction History with at least 11 entries, use page numbers and Previous/Next. | No missing or duplicated rows across pages; newest-first order, correct total and range. | 36 records: 10/10/10/6; matched API ordering; Next disabled on final page. | PASS |
| PG04 | On a later page, search/filter Products, and filter history by product or own transactions; clear filters. | Results reset to page 1, reflect filters, show empty state for no match and avoid invalid pages. | Search returned 2 shirts, no-match state and clear worked; product/own history filters reset to page 1 and clear restored 36 records. | PASS |
| PG05 | On a disposable DB, create/edit/delete a catalog record, including a last-page record. | List and counts refresh correctly; actions and role restrictions remain intact. | Temporary category create/view/edit/delete: 11 → 12 → 11; controls and list refreshed. | PASS |
| PG06 | Record a sale and a restock; try a rapid double click; check stock and history. | One movement per accepted submission, correct stock and refreshed history; B05 protection remains intact. | Sale reduced stock by 1; restock added 2; two synchronous clicks created only one sale; history increased by 2. | PASS |
| PG07 | Check pagination at 1280 × 720 and run npm run build. | Controls are readable and fit the layout; production build succeeds. | All four list pages fit 1280 × 720 without horizontal overflow; production build succeeded independently and on Windows. | PASS |

### Post-pagination automated checks — 24 Dec 2026

| Check | Result | Status |
|---|---|---|
| pytest (Windows, Python 3.13.17, pytest 9.2.0) | 30 passed in 0.11 s | PASS |
| Django inventory.tests (Windows) | 46 tests in 1.836 s, OK | PASS |
| Vite 8.4.5 production build (Windows) | 970 ms, successful | PASS |
| Frontend lint (Windows) | 0 errors; 10 existing warnings | PASS (with warnings) |
| Pagination browser regression | PG01–PG07: 7/7 PASS | PASS |

These seven checks are additional to the historical 28 functional cases and 46 browser checks, not replacements or a revised count of SRS cases. Automated test-suite counts are separate from manual test counts.

### Post-pagination performance — supporting regression evidence

Independent headless Chromium/Playwright, cache disabled, five reloads per page; resource completion (maximum responseEnd), network idle and page-content assertions. Times in milliseconds. This is supporting evidence, not a repeat of the exact demo-laptop Chrome DevTools Finish measurement in the SRS.

| Page | Five measurements (ms) |
|---|---|
| Dashboard | 270, 257, 222, 228, 339 |
| Products | 307, 363, 373, 217, 226 |
| Categories | 283, 283, 250, 286, 276 |
| Suppliers | 300, 231, 199, 212, 182 |
| Transactions | 252, 233, 227, 242, 286 |
| Simulator | 230, 243, 229, 198, 299 |
| Profile | 252, 250, 230, 329, 330 |
| Users | 325, 379, 225, 234, 214 |

All 40 measurements were below 2 s (maximum 379 ms, mean 262.8 ms). Five simulator click-to-response measurements: 70.2, 49.5, 59.1, 55.5, 43.0 ms; successful responses and results shown. The original NFR03 PASS and its formal 24 Dec demo-laptop evidence remain unchanged.

Final release sign-off: rebuild the submission ZIP from the merged documentation release and repeat the fresh-folder installation and offline smoke test. These final-package checks have not yet been executed for the rebuilt archive; the earlier F21/NFR07 PASS remains historical.
