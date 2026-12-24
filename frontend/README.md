# StockCheck Frontend

StockCheck is an inventory management and restock recommendation system for small businesses.

## Technology Stack

- React 18
- Vite
- React Router
- Bootstrap
- Chart.js
- React Chart.js 2
- Lucide React
- Manrope font
- Django REST Framework backend

## Development Environment

- Node.js: 24.12.0
- npm: 11.6.2
- Python: 3.13.17
- Django: 5.2.20
- Database: SQLite

## Installation

From the repository root:

```bash
cd frontend
npm ci
```

## Run the Frontend

```bash
npm run dev
```

Open http://localhost:5173 in your browser.

## Backend Connection

The frontend uses a Vite proxy to forward `/api` requests to the Django backend at:

```text
http://127.0.0.1:8000
```

Follow [backend/README.md](../backend/README.md) to set up and run the backend.

Both frontend and backend servers must be running for live API integration.

## API Service

The reusable API service is located at:

```text
src/services/api.js
```

It handles JSON requests, Bearer token authentication headers, HTTP responses and API errors.

## Security and Local Files

Do not commit local environment files, credentials, databases, virtual environments, installed dependencies or generated build output.

## Development Workflow

Develop features on separate branches and open pull requests into `main`. Each pull request should contain a clear description and relevant testing evidence.

## Current Status

The implemented UI includes login, registration, dashboard, Products, Categories, Suppliers, Transactions, What-if simulator, My profile and ADMIN-only Users.

## List pagination (PR #25)

`src/components/PaginatedList.jsx` renders up to 10 records per page, a record range, and Previous/Next and page-number controls when more than one page exists. The shared Catalog page uses it for Products, Categories and Suppliers; Transactions uses it for history. Filters and list reloads reset the page. Pagination is client-side, after the API returns the filtered list; API contracts, database schema and role permissions remain unchanged.

## Build and regression testing

```bash
npm run build
```

See [frontend test checklist](../docs/frontend_test_checklist.md) and [recorded QA results](../docs/test_cases.md). On Windows, use `npm.cmd` if PowerShell blocks the npm script.