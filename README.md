# BizLedger

A multi-tenant business management platform (inventory, sales, purchases,
customers, suppliers, reporting) for small and medium businesses, built with
FastAPI + PostgreSQL. AI/ML features (forecasting, segmentation, etc.) will
be added in later milestones on top of this foundation.

> **Milestone 3A status:** Project foundation, all 10 SQLAlchemy models, and
> full database migration infrastructure (Alembic) are complete. No
> authentication, CRUD APIs, or business logic exist yet.

## Tech Stack

- **Backend:** FastAPI, Python 3.12
- **Database:** PostgreSQL, SQLAlchemy 2.0, Alembic
- **Validation/Config:** Pydantic v2, pydantic-settings
- **Auth (later milestone):** JWT

## Project Structure

```
bizledger/
├── app/
│   ├── main.py              # FastAPI app creation & wiring (entrypoint)
│   ├── core/
│   │   ├── config.py        # Typed settings, loaded from .env
│   │   └── logging.py       # Logging setup
│   ├── db/
│   │   └── session.py       # SQLAlchemy engine, session factory, Base
│   ├── models/               # SQLAlchemy 2.0 ORM models (10 tables)
│   │   ├── mixins.py          # UUID PK, timestamp, soft-delete mixins
│   │   ├── enums.py           # Shared enum types
│   │   └── ...                 # business.py, user.py, customer.py, etc.
│   └── api/
│       └── v1/
│           ├── router.py            # Aggregates all v1 endpoint routers
│           └── endpoints/
│               └── health.py        # GET /api/v1/health
├── alembic/                   # Database migration environment
│   ├── env.py                  # Wires Alembic to app settings + models
│   └── versions/                # Individual migration scripts
├── scripts/
│   ├── init_db.py             # First-time setup: apply all migrations
│   └── reset_db.py            # Wipe & rebuild the schema from scratch
├── tests/                    # Test suite (empty for now)
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

**Why this layout?** Each folder has one job:
- `core/` — cross-cutting concerns every feature needs (config, logging).
- `db/` — database plumbing, separate from the models that use it.
- `models/` — the data shape of the system, one file per table.
- `alembic/` — the versioned history of how the database schema got to its
  current state, kept separate from the models that describe its *current*
  state.
- `api/v1/endpoints/` — one file per resource (customers, products, ...),
  so features can be added without touching unrelated code.

This is a lightweight version of **Clean Architecture**: routing, configuration,
database concerns, and schema versioning are already separated so that
business logic (added in later milestones) doesn't get tangled up with
framework details.

## Prerequisites

- Python 3.12+
- PostgreSQL 14+ running locally or accessible remotely
- `pip` / `venv`

## Setup Instructions

### 1. Clone and enter the project
```bash
git clone <your-repo-url> bizledger
cd bizledger
```

### 2. Create and activate a virtual environment
```bash
python3.12 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Then edit `.env` and set a real `DATABASE_URL` pointing at your PostgreSQL
instance (see below).

## PostgreSQL Setup

### Option A: Local PostgreSQL install

Install PostgreSQL 14+ for your OS (e.g. `apt install postgresql` on
Ubuntu/Debian, `brew install postgresql@16` on macOS), then create a
database and user for BizLedger:

```bash
sudo -u postgres psql
```
```sql
CREATE USER bizledger_user WITH PASSWORD 'bizledger_pass';
CREATE DATABASE bizledger_db OWNER bizledger_user;
\q
```

Then set `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql://bizledger_user:bizledger_pass@localhost:5432/bizledger_db
```

### Option B: Docker

```bash
docker run --name bizledger-postgres \
  -e POSTGRES_USER=bizledger_user \
  -e POSTGRES_PASSWORD=bizledger_pass \
  -e POSTGRES_DB=bizledger_db \
  -p 5432:5432 \
  -d postgres:16
```
`DATABASE_URL` in `.env` stays the same as Option A.

### Applying the schema

Once `DATABASE_URL` points at a real, empty database, apply the schema with
either of the following (they do the same thing):

```bash
python scripts/init_db.py
# or, equivalently:
alembic upgrade head
```

`scripts/init_db.py` is a thin wrapper: it checks the database is reachable
first (with a clear error if not), then calls `alembic upgrade head`. It's
provided for a friendlier first-run experience, but Alembic itself remains
the single source of truth for schema changes — this script never bypasses
it or creates tables directly from the models.

To completely wipe and rebuild the schema (⚠️ **destroys all data** —
development use only):
```bash
python scripts/reset_db.py
```
This requires typing `RESET` to confirm. Use `--force` to skip the prompt
in scripts/CI.

## Running Alembic Migrations

### Common commands

| Command | What it does |
|---|---|
| `alembic upgrade head` | Apply all migrations up to the latest one |
| `alembic upgrade +1` | Apply just the next migration |
| `alembic downgrade -1` | Revert the most recently applied migration |
| `alembic downgrade base` | Revert **all** migrations (empty schema) |
| `alembic current` | Show which migration the database is currently at |
| `alembic history` | List all migrations in order |
| `alembic check` | Compare models vs. the database; fails if they've drifted |
| `alembic revision --autogenerate -m "message"` | Generate a new migration from model changes |

### Creating a new migration (after changing a model)

```bash
# 1. Edit a model in app/models/
# 2. Generate a migration by diffing models against the live database:
alembic revision --autogenerate -m "add loyalty_points to customers"
# 3. Open the generated file in alembic/versions/ and READ it —
#    autogenerate is a strong starting point, not a guarantee. It cannot
#    detect things like column renames (it sees them as a drop + an add)
#    or data migrations, so review before applying.
# 4. Apply it:
alembic upgrade head
```

### Run the development server

```bash
uvicorn app.main:app --reload
```

### Verify it's working
- API root: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/api/v1/health
- Interactive API docs (auto-generated by FastAPI): http://127.0.0.1:8000/docs

You should see console logs like:
```
2026-07-03 12:00:00 | INFO     | app.main | BizLedger starting up in 'development' mode
```

## What's NOT in this milestone (by design)

- Authentication (JWT)
- Any CRUD business endpoints (customers, products, invoices, etc.)
- Pydantic schemas, services, or repositories
- Seed/sample data
- Frontend
- AI/ML modules

These are deliberately excluded so each milestone stays small, reviewable,
and easy to understand before the next layer is added.

## Roadmap (high level)

1. **Project foundation** ✅
2. **Database models** ✅
3. **Database infrastructure (Alembic)** ← you are here
4. Authentication (JWT) + user management
5. Customers, suppliers, products, inventory
6. Purchases, sales invoices, payments
7. Reports, dashboard, analytics
8. AI/ML modules (forecasting, segmentation, assistant)
