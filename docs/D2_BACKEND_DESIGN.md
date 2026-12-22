# StockCheck D-2 — Backend design contribution

Owner: Tang (Backend). Date: 21 December 2026.

This is the backend contribution to D-2, based on the supplied **StockCheck SRS
(D-1), 21 December 2026**, especially sections 3–8 and 10, and **StockCheck API
contract: dashboard and simulator, 21 December 2026**. It does not replace Poom's
final report or the required frontend wireframes. Calculation formulas and seed
data are Alvi's work, reused unchanged from `feature/analytics` commit
`520720bc31e1a361ff4bfb75937fd3ace5dff77e`.

## 1. Three-tier architecture

```mermaid
flowchart TD
    subgraph Presentation["Presentation tier — React 18 / Vite"]
        UI["Login, catalog, transactions, dashboard, simulator, profile"]
    end
    subgraph Application["Application tier — Django 5.2 / DRF"]
        API["JSON API and JWT authentication"]
        Rules["Validation, role checks and inventory services"]
        Engine["Alvi's analytics.py — pure calculations"]
        API --> Rules
        Rules --> Engine
    end
    subgraph Persistence["Data tier — SQLite"]
        DB[("Five domain tables, constraints and atomic commits")]
    end
    UI -->|"HTTP JSON, Bearer token; Vite /api proxy"| API
    Rules -->|"Django ORM"| DB
```

The browser owns presentation and charts. The API owns authentication, validation,
authorization and business rules. The database enforces keys and constraints.
Forecast results are computed on request and never persisted. Only localhost
execution is in scope; frontend and backend do not render each other's pages.

## 2. ER diagram

```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : records
    CATEGORIES ||--o{ PRODUCTS : classifies
    SUPPLIERS ||--o{ PRODUCTS : supplies
    PRODUCTS ||--o{ TRANSACTIONS : has
    USERS {
        int id PK
        string email UK
        string password "BCryptSHA256 hash"
        string name
        string role "USER or ADMIN"
        boolean is_active
        int token_version
        datetime date_joined
        datetime last_login
        boolean is_staff
        boolean is_superuser
        string first_name
        string last_name
    }
    CATEGORIES {
        int id PK
        string name UK
    }
    SUPPLIERS {
        int id PK
        string name
        string contact
        int lead_time
    }
    PRODUCTS {
        int id PK
        int category_id FK
        int supplier_id FK
        string name
        int unit_cost_fen
        int current_stock
        int buffer_days
        boolean active
        datetime created_at
    }
    TRANSACTIONS {
        int id PK
        int product_id FK
        int user_id FK
        string type "SALE or RESTOCK"
        int quantity
        date transaction_date
        datetime created_at
    }
```

All four domain foreign keys use `PROTECT`. Deleting an unused category or
supplier returns 204; deleting a referenced one returns 409. Deleting a product
with history returns its deactivated record (200), preserving the history.
Without history a product is physically deleted (204). Users have no delete
endpoint. Transactions have no update/delete endpoint.

These are five domain tables. Django also creates migration, auth, content-type
and AbstractUser group/permission infrastructure tables. Application RBAC uses
`role`; inherited staff/superuser flags do not grant API administrator access.

## 3. Common API contract

Base URL: `http://127.0.0.1:8000`. Routes below include `/api` and have **no trailing
slash**. Only registration and login are public. USER and ADMIN refer to the
authenticated database account, not claims supplied by the client.

Requests and responses are JSON with snake_case fields. List responses are
unpaginated arrays for this small-shop project. IDs and quantities are integer
JSON numbers, booleans are JSON booleans, and dates use `YYYY-MM-DD`.
Monetary inputs/outputs are integer fen; React divides by 100 for CNY display.
Names are trimmed. Unknown/read-only body fields are rejected, never ignored.

Error format: field errors are `{"quantity":["..."]}`; general errors are
`{"detail":"..."}`. No HTML tracebacks or credentials appear in API errors.
All routes may return 500 for unexpected errors. Unsupported methods return 405;
malformed JSON returns 400 and unsupported body media types return 415.
Every protected operation can return 401; ADMIN-only mutations also return 403.
The table lists operation-specific validation/conflict/missing-record errors.

### Response schemas

| Schema | Fields |
|---|---|
| Profile | `id`, `name`, `email`, `role` |
| User | Profile fields plus `is_active`; never `password` or `token_version` |
| Category | `id`, `name` |
| Supplier | `id`, `name`, `contact`, `lead_time` |
| Product | `id`, `name`, `category_id`, `supplier_id`, `unit_cost_fen`, `current_stock`, `buffer_days`, `active`, `created_at` |
| Transaction | `id`, `product_id`, `product_name`, `user_id`, `user_name`, `type`, `quantity`, `transaction_date`, `created_at` |

### API table — 26 method/path combinations

`*` marks required body fields. Query parameters are explicitly marked query.
PATCH bodies contain only changed fields. CRUD path names and authentication JSON
below are implementation decisions where the SRS does not prescribe names; the
two analytics routes follow the supplied PDF exactly.

| # | Method | Route | Permission | Body or query parameters | Success | Specific errors |
|---|---|---|---|---|---|---|
| 1 | POST | `/api/auth/register` | Public | `name*` (1–80 trimmed), `email*` (valid, ≤100, unique ignoring case), `password*` (≥8) | 201 Profile, role USER | 400 invalid/duplicate/extra fields, including role |
| 2 | POST | `/api/auth/login` | Public | `email*`, `password*` | 200 `{token,expires_in:3600,user:Profile}` | 400 malformed fields; 401 wrong credentials/blocked |
| 3 | POST | `/api/auth/logout` | USER, ADMIN | Empty object or no body | 200 `{detail:"Logged out."}` | 400 nonempty body |
| 4 | GET | `/api/auth/me` | USER, ADMIN | None | 200 Profile | — |
| 5 | PATCH | `/api/auth/me` | USER, ADMIN | Only `name*` (1–80 trimmed) | 200 Profile | 400 blank/long name or extra field |
| 6 | GET | `/api/products` | USER, ADMIN | Query: `search` partial case-insensitive name, `category_id`, `active=true|false` | 200 Product[] | 400 invalid filter |
| 7 | POST | `/api/products` | ADMIN | `name*`, `category_id*`, `supplier_id*`, `unit_cost_fen*` ≥0, `current_stock*` ≥0, optional `buffer_days` ≥0 (default 0), `active` (default true) | 201 Product | 400 invalid data/FK |
| 8 | GET | `/api/products/{id}` | USER, ADMIN | Path: id | 200 Product | 404 |
| 9 | PATCH | `/api/products/{id}` | ADMIN | Any create field except `current_stock`; timestamps/id also forbidden | 200 Product | 400 invalid/stock write; 404 |
| 10 | DELETE | `/api/products/{id}` | ADMIN | Path: id | 204 if no history; 200 deactivated Product otherwise | 404 |
| 11 | GET | `/api/categories` | USER, ADMIN | None | 200 Category[] | — |
| 12 | POST | `/api/categories` | ADMIN | `name*` (1–80, unique) | 201 Category | 400 invalid/duplicate |
| 13 | GET | `/api/categories/{id}` | USER, ADMIN | Path: id | 200 Category | 404 |
| 14 | PATCH | `/api/categories/{id}` | ADMIN | `name` | 200 Category | 400 invalid/duplicate; 404 |
| 15 | DELETE | `/api/categories/{id}` | ADMIN | Path: id | 204 | 404; 409 referenced |
| 16 | GET | `/api/suppliers` | USER, ADMIN | None | 200 Supplier[] | — |
| 17 | POST | `/api/suppliers` | ADMIN | `name*` (1–100), `lead_time*` ≥1, optional `contact` ≤120 | 201 Supplier | 400 invalid |
| 18 | GET | `/api/suppliers/{id}` | USER, ADMIN | Path: id | 200 Supplier | 404 |
| 19 | PATCH | `/api/suppliers/{id}` | ADMIN | `name`, `lead_time`, `contact` | 200 Supplier | 400 invalid; 404 |
| 20 | DELETE | `/api/suppliers/{id}` | ADMIN | Path: id | 204 | 404; 409 referenced |
| 21 | GET | `/api/transactions` | USER, ADMIN | Query: `product_id`, `mine=true|false` | 200 Transaction[], newest business date first, then creation time/id | 400 invalid filter |
| 22 | POST | `/api/transactions` | USER, ADMIN | `product_id*`, `type*` SALE/RESTOCK, `quantity*` ≥1 whole units, `transaction_date*` | 201 Transaction | 400 invalid/oversell/inactive/user_id supplied; 404 product |
| 23 | GET | `/api/admin/users` | ADMIN | None | 200 User[] | — |
| 24 | PATCH | `/api/admin/users/{id}` | ADMIN | At least one of `role` USER/ADMIN, `is_active` boolean | 200 User | 400 invalid/extra; 404; 409 last active ADMIN |
| 25 | GET | `/api/dashboard` | USER, ADMIN | None | 200 dashboard object below | — |
| 26 | POST | `/api/simulate` | USER, ADMIN | `product_id*`; optional `demand_change_percent` −100..1000 (default 0), `lead_time` 1..365, `current_stock` ≥0, `buffer_days` 0..365 | 200 simulation object below, `saved:false` | 400 invalid/extra/inactive; 404 product |

To avoid storage overflow, integer request fields have the SQLite/Django portable
INT upper bound 2,147,483,647; the simulator's tighter day limits take precedence.
A restock that would exceed that stock bound returns 400 without changes.

### Authentication and profile example

```json
{
  "token": "<JWT access token>",
  "expires_in": 3600,
  "user": {"id": 1, "name": "Demo administrator", "email": "<demo email>", "role": "ADMIN"}
}
```

Passwords are encoded with `BCryptSHA256PasswordHasher`; signing keys are random and loaded from an ignored local .env. An access token expires in 60 minutes and contains the
account's token_version. Every request looks up the active user and compares the
version. Logout atomically increments the version, invalidating all earlier
tokens. Role/status changes also increment it, so an old token cannot revive on
unblock. No refresh-token route is included in the 26 operations.

`PATCH /api/auth/me` accepts only `{"name":"New display name"}`. A body containing
`id`, `email`, `role`, `status`, `is_active` or another extra field is rejected
entirely, including any otherwise-valid name change.

## 4. Analytics contract integration

History window: seven calendar dates ending at the latest `transaction_date`
across the database. A product created after the window start lacks a complete
window. Missing sales dates count as zero sales. Active products form the metric
rows/cards; the daily chart sums historical SALE quantities across all products.

Dashboard response example (the actual seed response contains five products):

```json
{
  "history_window": {"start":"2026-12-14","end":"2026-12-20","days":7},
  "totals": {
    "total_units":555,
    "total_value_fen":2377500,
    "products_needing_attention":2,
    "status_counts":{"OUT_OF_STOCK":0,"NO_FORECAST":0,"STOCKOUT_RISK":1,"REORDER":1,"SUFFICIENT":3}
  },
  "products":[{
    "product_id":1,"name":"White T-shirt","category":"T-shirts",
    "supplier":"Nanjing Cotton Co. (demo)","current_stock":100,
    "unit_cost_fen":6000,"lead_time":7,"buffer_days":2,
    "average_daily_sales":15.0,"days_remaining":6.7,"lead_time_demand":105.0,
    "safety_stock":30,"reorder_point":135,"expected_shortage":5,
    "inventory_value_fen":600000,"status":"STOCKOUT_RISK",
    "message":"Stock will run out before a new delivery arrives."
  }],
  "daily_sales":[
    {"date":"2026-12-14","units":63},{"date":"2026-12-15","units":48},
    {"date":"2026-12-16","units":53},{"date":"2026-12-17","units":58},
    {"date":"2026-12-18","units":43},{"date":"2026-12-19","units":58},
    {"date":"2026-12-20","units":48}
  ]
}
```

`POST /api/simulate` request: `{"product_id":1,"lead_time":8}`.
Omitted overrides use the product/supplier's real values. Response:

```json
{
  "product_id":1,"name":"White T-shirt","saved":false,
  "inputs":{"demand_change_percent":0,"lead_time":8,"current_stock":100,"buffer_days":2},
  "baseline":{
    "daily_demand":15.0,"days_remaining":6.7,"lead_time_demand":105.0,
    "safety_stock":30,"reorder_point":135,"expected_shortage":5,
    "status":"STOCKOUT_RISK","message":"Stock will run out before a new delivery arrives."
  },
  "simulated":{
    "daily_demand":15.0,"days_remaining":6.7,"lead_time_demand":120.0,
    "safety_stock":30,"reorder_point":150,"expected_shortage":20,
    "status":"STOCKOUT_RISK","message":"Stock will run out before a new delivery arrives."
  }
}
```

Both simulation blocks use `daily_demand` and exclude inventory value.
Risk status follows the SRS: stock = 0 returns OUT_OF_STOCK, even with
incomplete history. Stock > 0 with incomplete history returns NO_FORECAST.
With incomplete history, days_remaining is null.
No products gives zero dashboard totals and empty product and chart arrays;
`history_window` is null if there is no transaction date.

The PDF lists choices for team confirmation. This implementation adopts them
because Tang asked to follow that contract: latest-transaction history end,
pre-window seed creation dates, DRF error bodies, specified simulator limits,
400 for inactive simulation, and no trailing slash. Final team sign-off and
Poom's status colours remain team decisions; this document does not claim the
instructor has approved the open questions in SRS section 10.

## 5. Activity diagram — stock and history

```mermaid
flowchart TD
    Start(["Submit sale or restock"])
    Auth{"Valid JWT and active account?"}
    Validate{"Valid fields and quantity?"}
    Begin["Begin SQLite IMMEDIATE transaction"]
    Check{"Product exists, active, enough stock?"}
    Update["Conditionally update stock"]
    History["Insert history with authenticated user"]
    Saved{"Both writes succeeded?"}
    Commit["Commit both writes"]
    Rollback["Roll back both writes"]
    Error["Return JSON error; keep screen values"]
    Refresh["Return 201; React refreshes dashboard"]
    Done(["End"])
    Start --> Auth
    Auth -->|No| Error
    Auth -->|Yes| Validate
    Validate -->|No| Error
    Validate -->|Yes| Begin
    Begin --> Check
    Check -->|No| Rollback
    Check -->|Yes| Update
    Update --> History
    History --> Saved
    Saved -->|No| Rollback
    Saved -->|Yes| Commit
    Rollback --> Error
    Commit --> Refresh
    Refresh --> Done
    Error --> Done
```

Implementation: `inventory.services.record_movement`. The conditional update
prevents overselling; SQLite's IMMEDIATE transaction mode serializes writers
before reads. An exception before history is saved rolls back stock. A client
error never commits stock/history. There are no background dashboard writes.

## 6. Seed design and verification

`seed_demo` requires both DEBUG=True and ALLOW_DEMO_SEED=1, accepts only an
empty domain database and refuses reruns without changing existing data. Admin
email/password/name come from environment variables loaded from the ignored .env.
The import validates model rows and foreign keys and runs in one atomic
transaction. Products are dated before the historical window and final stocks
are inserted directly; historical movements do not replay inventory updates.
No credentials or signing key are tracked or printed. See API_DECISIONS.md.

Expected final seed stock: 100, 150, 45, 200, 60 (555 total), 36 movements, total
cost 2,377,500 fen, and two products needing attention. The dashboard/simulator
tests assert the PDF JSON numbers and prove that simulations do not mutate rows.

## 7. Verification and remaining team work

The architecture, five-domain-table ER diagram and 26 API operations
were checked against main commit 85e1452 on 22 December 2026.

Recorded backend verification includes 46 Django tests, 30 calculation
and contract tests, HTTP verification, schema export/import and restart
persistence. Python 3.13 and second-laptop fresh-clone/offline API checks
have also been completed. See the saved evidence in docs/ and
BACKEND_HANDOFF.md for the tested revisions and execution details.

Browser login and dashboard integration have been demonstrated on
Tang's and Alvi's laptops. These results do not establish that every
frontend page or non-functional requirement has passed.

Remaining work:
- Poom supplies the required wireframes and assembles the final D-2 report.
- Tang checks API integration and fixes confirmed backend defects.
- Alvi maintains D-3 traceability and records executed frontend checks.
- The team completes remaining page, usability, performance and offline
  chart checks, recording the tested commit and actual results.
- The team installs and runs the final submission ZIP using its README.

The final ZIP installation check remains separate from fresh-clone
verification. Update this design contribution if later implementation
changes alter models, routes, permissions or response fields.

Technical references consulted for implementation:

- Django 5.2, custom user model: https://docs.djangoproject.com/en/5.2/topics/auth/customizing/
- Django 5.2, atomic transactions: https://docs.djangoproject.com/en/5.2/topics/db/transactions/
- Simple JWT settings: https://django-rest-framework-simplejwt.readthedocs.io/en/stable/settings.html
