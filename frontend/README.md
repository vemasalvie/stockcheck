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

Follow `docs/START_HERE_TANG.md` in the repository root to set up and run the backend.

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

The frontend development environment, Vite proxy and reusable API service are configured. UI pages and authentication flows will be implemented in subsequent pull requests.