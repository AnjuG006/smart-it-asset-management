# Smart IT Asset & Subscription Management System

An internal platform to manage employees, company-owned IT assets and software
subscriptions, monitor recurring technology expenses, and spot upcoming renewals
and warranty expiries.

![Dashboard](screenshots/01-dashboard.png)

## Features

- **Employees** – create, edit, search, filter by department and status. Employee ID and email are unique (ignoring case).
- **IT assets** – register, list, search (name, Asset ID, serial number), filter (category, status, employee), sort (price, purchase date), edit, assign, unassign, change status.
- **Subscriptions** – register, list, filter, edit, change status, update cost, licenses, renewal date and auto-renewal, renew with calendar-based dates.
- **Dashboard** – all 12 summary metrics, five visualizations (expense by category and by provider, assets by category and by status, license utilization), upcoming renewals and expiring warranties.
- **UI** – responsive layout, client and server validation, loading, empty and error states, confirmation messages.
- **Bonus** – assignment history, renewal history, CSV export, automated API tests, Swagger/OpenAPI docs.

## Technology stack

| Layer | Choice |
|---|---|
| Frontend | Next.js (App Router), React, Recharts, plain CSS |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic 2 |
| Database | PostgreSQL |
| Tests | pytest against a real PostgreSQL database |

## Project structure

```
backend/app/
  main.py          App setup, CORS, routers
  config.py        Environment settings
  database.py      Engine and per-request session
  models.py        ORM mappings
  schemas.py       Request validation and response shapes
  errors.py        Consistent error responses
  routers/         employees, assets, subscriptions, dashboard
  services/        dates.py (IST, renewals), expenses.py (money)
frontend/
  app/             One folder per page
  components/      Forms, charts, shared UI
  lib/             API client, data hook, formatting
db/                schema.sql, seed.sql
tests/             Business rule and API tests
screenshots/
```

## Prerequisites

- Python 3.11 or newer
- Node.js 20.9 or newer
- PostgreSQL 14 or newer

## Installation and setup

### 1. Get the code

```bash
git clone <your-repository-url>
cd <repository-folder>
```

### 2. Create the database

In `psql` as a PostgreSQL administrator:

```sql
CREATE USER it_app WITH PASSWORD 'choose-a-password';
CREATE DATABASE it_assets OWNER it_app;
CREATE DATABASE it_assets_test OWNER it_app;   -- only needed for tests
```

### 3. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp ../.env.example .env            # then edit DATABASE_URL
python -m app.init_db --seed       # creates tables and loads sample data
uvicorn app.main:app --reload --port 8000
```

API: http://localhost:8000 · Swagger UI: http://localhost:8000/docs

`init_db` **drops and recreates** the tables. Leave out `--seed` for an empty database.
You can use `psql` instead:

```bash
psql -h localhost -U it_app -d it_assets -f db/schema.sql
psql -h localhost -U it_app -d it_assets -f db/seed.sql
```

### 4. Frontend (second terminal)

```bash
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm run dev
```

Open http://localhost:3000. For a production build: `npm run build && npm start`.

The `.env.local` file is optional if the API runs on port 8000. On Windows, create it in a text editor.

## Environment variables

| Name | Used by | Meaning |
|---|---|---|
| `DATABASE_URL` | backend | `postgresql+psycopg://user:password@host:5432/it_assets` (URL-encode special characters in the password) |
| `CORS_ORIGINS` | backend | Comma-separated frontend origins. Default `http://localhost:3000` |
| `TEST_DATABASE_URL` | tests | A separate, disposable database. Tests wipe it |
| `NEXT_PUBLIC_API_URL` | frontend | Backend base URL. Read at build time |

## Sample data

6 fictional employees (one inactive), 12 assets across all 7 categories and all 4
statuses, and 10 subscriptions across all 4 billing cycles, including cancelled
and expired ones. Dates are **relative to today (IST)**, so upcoming renewals and
expiring warranties appear whenever you load it. All names and costs are illustrative.

## API documentation

Full request and response schemas are in Swagger UI at `/docs`.

| Method and path | Purpose |
|---|---|
| `POST /employees` | Create employee |
| `GET /employees?department=&status=&q=` | List employees |
| `GET /employees/departments` | Distinct departments |
| `GET /employees/{id}` · `PATCH /employees/{id}` | Read / update |
| `POST /assets` | Register asset (always starts `Available`) |
| `GET /assets?category=&status=&assigned_employee_id=&q=&sort_by=&order=` | List; `sort_by` is `asset_code`, `purchase_price` or `purchase_date` |
| `GET /assets/{id}` · `PATCH /assets/{id}` | Read (with history) / update details, status, notes |
| `POST /assets/{id}/assign` | Body `{"employee_id": 1}` |
| `POST /assets/{id}/unassign` | Return the asset |
| `GET /assets/export` | CSV, same filters as the list |
| `POST /subscriptions` | Register subscription |
| `GET /subscriptions?status=&category=&billing_cycle=&q=&sort_by=&order=` | List |
| `GET /subscriptions/{id}` · `PATCH /subscriptions/{id}` | Read (with history) / update |
| `POST /subscriptions/{id}/renew` | Optional body `{"expected_renewal_date": "2027-01-15"}` |
| `GET /subscriptions/export` | CSV |
| `GET /dashboard/summary` | Summary cards, asset distribution, expiring warranties |
| `GET /dashboard/expenses` | Expense by category and provider, utilization |
| `GET /dashboard/upcoming-renewals` | Renewals within 30 days |
| `GET /health` | API and database check |

`{id}` is the numeric primary key, not the Employee ID or Asset ID code.

### Response format

```json
{ "success": true, "data": {}, "message": "Asset registered successfully." }
```

```json
{ "success": false,
  "error": { "code": "conflict", "message": "This Asset ID is already in use.",
             "details": [{ "field": "asset_code", "message": "This Asset ID is already in use." }] } }
```

| Status | Meaning |
|---|---|
| 200 / 201 | Success / created |
| 404 | Resource does not exist |
| 409 | Duplicate value, or the action is not allowed in the current state |
| 422 | Invalid input |
| 500 | Unexpected error (details are logged, not returned) |

Money is sent as a decimal **string** (`"52124.92"`) to avoid floating-point loss.

## Business logic

**Expenses** (only `Active` subscriptions; cancelled and expired are excluded)

| Cycle | Monthly equivalent | Annual equivalent |
|---|---|---|
| Monthly | cost | cost × 12 |
| Quarterly | cost / 3 | cost × 4 |
| Half-Yearly | cost / 6 | cost × 2 |
| Yearly | cost / 12 | cost |

Calculations use `Decimal`. Totals are added unrounded and rounded once (half-up, 2 places),
so a total can differ by ₹0.01 from the sum of the rounded rows.

**Licenses.** Utilization = used / purchased × 100. Below 50% is highlighted (exactly 50% is not).
Unused cost = monthly equivalent × unused / purchased. It is an estimated allocation, not guaranteed savings.

**Renewals.** One cycle is added in calendar months (1, 3, 6 or 12). If the day does not exist
in the target month it becomes the last day (31 Jan → 28 Feb), and the start date's day is
restored afterwards (28 Feb → 31 Mar). Auto-renewal is informational only.

**Dates.** "Today" is always the current date in `Asia/Kolkata`. "Within 30 days" includes
today and day 30. Warranty alerts exclude retired assets.

**Assignment rules**

- Only an `Available` asset can be assigned, and only to an `Active` employee.
- Assigning sets `Assigned`; unassigning sets `Available`.
- An assigned asset must be unassigned before it can be marked Under Maintenance or Retired.

## Design decisions

- **Rules live in the database too.** `CHECK` constraints and unique indexes reject bad data even if it bypasses the API. One constraint guarantees an asset has an assignee exactly when its status is `Assigned`.
- **Concurrency.** Assign, renew and update lock the row (`SELECT … FOR UPDATE`), so two simultaneous requests cannot both assign one asset.
- **One assignee** is guaranteed by the single `assigned_employee_id` column.
- **Two extra tables.** `asset_assignments` and `subscription_renewals` keep history.
- **Status is set by the user.** A subscription is not switched to `Expired` automatically; overdue active ones are marked "overdue" in the list.

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && cd ..
export TEST_DATABASE_URL=postgresql+psycopg://it_app:your-password@localhost:5432/it_assets_test
# Windows PowerShell: $env:TEST_DATABASE_URL="postgresql+psycopg://..."
python -m pytest
```

## Known limitations

- No authentication or role-based access control, so do not expose it publicly with real data.
- Lists are not paginated.
- Records cannot be deleted; use Inactive, Retired or Cancelled.
- Making an employee inactive does not unassign their assets; the asset page prompts for collection.
- No database migration tool; `schema.sql` recreates the tables.
- Monthly and annual figures are estimates of recurring cost, not an accounting record of payments.
- Frontend has no automated tests.
- Not deployed.

## Screenshots

| | |
|---|---|
| ![Asset list](screenshots/02-asset-list.png) | ![Asset detail](screenshots/03-asset-detail.png) |
| ![Subscription list](screenshots/04-subscription-list.png) | ![Subscription detail](screenshots/05-subscription-detail.png) |
