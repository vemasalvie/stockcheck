# StockCheck — Frontend Test Checklist

Owner: Vemas Alvieno Dian Saputra (QA). For: Sinkunathan Thanapisit (frontend) and the whole team.
Purpose: the exact checks the React pages must pass. Results go into `docs/test_cases.md` and the D-3 Test Report.

## Setup for every test session

1. Use a disposable test database. Back up existing data before any reset, then stop Django, remove only the disposable demo database and run `migrate` and `seed_demo`.
2. Terminal 1: `.\.venv\Scripts\python.exe backend\dev.py runserver 127.0.0.1:8000`
3. Terminal 2: `cd frontend`, then `npm.cmd run dev` (`npm.cmd` avoids the PowerShell script block).
4. Chrome at http://localhost:5173, window 1280 × 720 (DevTools → device toolbar → Responsive → 1280 × 720).
5. Record: date, commit (`git rev-parse --short HEAD`), browser, result, screenshot name.

Accounts: demo ADMIN (from `backend\.env`), plus two USER accounts registered in the app (Staff A, Staff B).

## 1. Login and registration (F01–F07, F22)

| # | Step | Expected |
|---|---|---|
| L1 | Log in as demo ADMIN | Lands on the dashboard; name and role ADMIN shown |
| L2 | Log in with a wrong password | Clear error message, stays on login, no crash |
| L3 | Register Staff A (name, email, 8+ character password) | Account created with role USER; no role picker on the form |
| L4 | Register again with the same email | Field error shown ("email already exists" or similar), not just "Request failed (400)" |
| L5 | Log out, press Back | Protected page is not shown; redirected to login |
| L6 | Open a protected page with no token (new private window) | Redirected to login |
| L7 | Expired or invalid token (delete or edit it in DevTools → Application) | Next API call returns 401 and the app sends the user to login |

## 2. Dashboard (FR13, FR14) — numbers from the seed data

| # | Check | Expected |
|---|---|---|
| D1 | Stat cards | Total units **555**, inventory value **¥23,775**, need attention **2** |
| D2 | Daily sales chart, 14–20 Dec 2026 | **63, 48, 53, 58, 43, 58, 48** (total 371) |
| D3 | Status counts | Sufficient **3**, Reorder **1**, Stockout risk **1**, Out of stock **0**, No forecast **0** |
| D4 | White T-shirt | STOCKOUT_RISK, 6.7 days left, reorder point 135, 5 units short |
| D5 | Hoodie | REORDER, 7.5 days left, reorder point 54 |
| D6 | After recording a sale of 3 White T-shirts | Units 552; White T-shirt stock 97; chart and statuses refresh |
| D7 | Money | Shown in yuan (fen ÷ 100), e.g. ¥60.00, never raw fen |

## 3. Catalog — products, categories, suppliers (F08–F12, F19, F23–F25)

| # | Step | ADMIN expected | USER expected |
|---|---|---|---|
| C1 | Open Products, Categories, Suppliers | All lists load | All lists load (read only) |
| C2 | Add / Edit / Delete buttons | Visible | **Hidden** (not just disabled) |
| C3 | Create a category, rename it, delete it | Each change shows at once; edits use PATCH | — |
| C4 | Create a supplier with lead time 0 | Field error, nothing saved | — |
| C5 | Edit a product | Name, price, category, supplier editable; **stock not editable** here | — |
| C6 | Delete a category or supplier that products use | Clear message (409), nothing deleted | — |
| C7 | Delete a product that has sales history | Shown as deactivated, not an error; history kept | — |
| C8 | Search "shirt"; filter by category | Only matching products | Same |

## 4. Transactions — sale, restock, history (F13–F16, FR12)

| # | Step | Expected |
|---|---|---|
| T1 | Sell 10 of a product with stock 100 | Success message; stock 90; new SALE row in history |
| T2 | Restock 50 | Stock +50; new RESTOCK row |
| T3 | Sell more than the current stock | Clear error; stock and history unchanged |
| T4 | Quantity 0, −5, 2.5, empty | Validation message; nothing sent or nothing saved |
| T5 | Staff A and Staff B each record a sale; each uses "Mine" | Each sees only their own sale under "Mine"; all sales under "All" |
| T6 | Request body (DevTools → Network) | No `user_id` sent; date is YYYY-MM-DD |
| T7 | Double-click Submit | Only one transaction is created (button disabled while saving) |

## 5. What-if simulator (F17)

| # | Step | Expected |
|---|---|---|
| S1 | White T-shirt, lead time 5 → 8 | Baseline ROP 135 / shortage 5; simulated ROP **150** / shortage **20** |
| S2 | Demand +20% | Simulated demand **18** per day |
| S3 | After any simulation, open Products and the dashboard | Real stock and history unchanged ("nothing is saved" shown on the page) |
| S4 | Invalid input (lead time 0, demand −101%) | Field error shown, no crash |

## 6. Profile and user management (F26–F28, FR16, FR17)

| # | Step | Expected |
|---|---|---|
| P1 | Change own name, log out and in | New name kept; role unchanged |
| P2 | Blank name; 81 characters | Error message; 80 characters is accepted |
| P3 | USER account | No Users menu item; opening the Users URL directly is blocked |
| P4 | ADMIN: deactivate Staff B, then log in as Staff B | Login refused with a clear message |
| P5 | ADMIN: try to demote or deactivate the last admin | Clear message (409); nothing changes |

## 7. Error and loading states (F20, NFR05)

| # | Step | Expected |
|---|---|---|
| E1 | Stop Django, then submit a form or reload a page | Friendly error with a retry option; page does not go blank |
| E2 | Start Django again, press retry | Page recovers without a full reload |
| E3 | DevTools → Network → throttling "Slow 4G", reload each page | Loading indicator appears, then the content |
| E4 | Browser console (F12) on every page | No red errors in normal use |

## 8. Performance (NFR03)

DevTools → Network, Disable cache, No throttling. After a warm-up visit, reload each logged-in page five times and record Finish (including API requests); confirm data or empty state is displayed. Record the slowest and average timings. Measure five consecutive simulation requests separately. The 24 Dec results for commit `bca53f6` are preserved in test_cases.md.

| Page | Run 1–5 (ms) | Pass if |
|---|---|---|
| Dashboard | | every run < 2000 ms |
| Products | | every run < 2000 ms |
| Categories | | every run < 2000 ms |
| Suppliers | | every run < 2000 ms |
| Transactions | | every run < 2000 ms |
| What-if simulator | | every run < 2000 ms |
| My profile | | every run < 2000 ms |
| Users (ADMIN) | | every run < 2000 ms |
| Simulator: 5 simulation requests | | each < 1000 ms |

## 9. Usability at 1280 × 720 (NFR05) — both roles

| Page | One click from menu | No sideways scroll | Readable, nothing cut off | ADMIN | USER |
|---|---|---|---|---|---|
| Dashboard | | | | | |
| Products | | | | | |
| Categories | | | | | |
| Suppliers | | | | | |
| Transactions | | | | | |
| Simulator | | | | | |
| Profile | | | | | |
| Users (ADMIN only) | | | | | n/a |

## 10. Offline use with the frontend (NFR07)

Turn on Airplane mode (internet check must fail), with Django and Vite already running.

| # | Step | Expected |
|---|---|---|
| O1 | Log in | Works |
| O2 | Dashboard chart | Renders fully; fonts and icons look the same (no CDN downloads) |
| O3 | Record a sale | Works; stock updates |
| O4 | Run a simulation | Works |
| O5 | Restart Django, reload | Data from O3 still there |

Note for the frontend: fonts, icons and chart libraries must come from npm packages, not from a CDN or Google Fonts link, or O2 fails offline.

## 11. Code review points for frontend PRs (NFR06)

- One feature per PR, up to date with `main`, CI green.
- No `node_modules`, `dist`, `.env` or database in the PR.
- All API calls go through `src/services/api.js`; no hard-coded `http://127.0.0.1:8000`.
- Role checks use `user.role` from the login response; admin-only UI hidden for USER.
- Catalog edits use PATCH; transactions never send `user_id`.
- No leftover Vite demo content (counter, logos) or `console.log`.
- Clear names; components in `src/components/`, pages in `src/pages/`.

## 12. Pagination regression (PR #25)

Use a disposable demo database with enough records to cross a page boundary. Record tester, date, commit and evidence in test_cases.md.

| ID | Steps | Expected |
|---|---|---|
| PG01 | On a disposable demo DB, open Products with at least 11 records; navigate directly and with Previous/Next. | 10 records on first page; remaining records on last; correct ranges and disabled boundary controls. |
| PG02 | Create enough temporary categories and suppliers for two pages each. Repeat as ADMIN and USER. | Both lists paginate; existing ADMIN-only mutations remain unavailable to USER. |
| PG03 | On Transaction History with at least 11 entries, use page numbers and Previous/Next. | No missing or duplicated rows across pages; newest-first order, correct total and range. |
| PG04 | On a later page, search/filter Products, and filter history by product or own transactions; clear filters. | Results reset to page 1, reflect filters, show empty state for no match and avoid invalid pages. |
| PG05 | On a disposable DB, create/edit/delete a catalog record, including a last-page record. | List and counts refresh correctly; actions and role restrictions remain intact. |
| PG06 | Record a sale and a restock; try a rapid double click; check stock and history. | One movement per accepted submission, correct stock and refreshed history; B05 protection remains intact. |
| PG07 | Check pagination at 1280 × 720 and run npm run build. | Controls are readable and fit the layout; production build succeeds. |
