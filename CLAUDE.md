## What this is

Phase 1 of a butcher shop inventory system. Right now, this project does exactly
one thing: track suppliers and the deliveries they make. Nothing else exists yet.

## Stack

- Language: Python
- Backend: FastAPI
- ORM: SQLModel
- DB: PostgreSQL
- Migrations: Alembic
- Frontend: Jinja2 templates (server-rendered for now)
- Testing: Pytest

## Commands

- Install: `pip install -r requirements.txt`
- Dev server: `uvicorn main:app --reload`
- Test: `pytest`
- Single test: `pytest path/to/test_file.py::test_name`
- Migrate: `alembic upgrade head`
- New migration: `alembic revision --autogenerate -m "description"`

## Scope for now

Build:
- A `suppliers` table and basic CRUD (create, list)
- A `deliveries` table, each linked to one supplier, with basic CRUD (create, list)
- A minimal form/page for both

Don't build:
- Lots, sub-cuts, SKUs, transformations, waste tracking, yield %, FEFO logic
- Authentication
- POS/Scotweigh integration
- Any AI agent features

These are all planned for later phases — mentioning them here only so Claude
Code doesn't try to anticipate them early. Keep this schema small and clean;
it'll be extended, not rewritten, in later phases.

## Ground rules

- Parameterized queries always. No raw string interpolation into SQL, ever.
- No hard deletes on `suppliers` or `deliveries` — use an `active`/`archived`
  flag instead. This is a habit that matters a lot once lot-traceability
  requirements come into play later, so start it now.
- Keep business logic out of route/controller files — put it in a dedicated
  module so it's easy to test and easy to extend later.

## Schema (current)

```
Supplier
  id - PRIMARY KEY, INT
  name - VARCHAR(100)
  contact_email - VARCHAR(100)
  contact_number - VARCHAR(20)
  active - BOOLEAN, DEFAULT true

Delivery
  id - PRIMARY KEY, INT
  supplier_id -> Supplier.id - FOREIGN KEY, INT
  date - DATE
  description - VARCHAR(255)
  weight_received - NUMERIC - KG
  active - BOOLEAN, DEFAULT true
```

## Layout

- `/suppliers` — information on the butcher shops suppliers
- `/deliveries` — information on the product brought in from the suppliers

## Roadmap (not being built yet — for orientation only)

1. This slice: Supplier + Delivery
2. Add `Lot`, tied to `Delivery`; basic inventory quantities
3. Yield/breakdown logic, waste categories, FEFO
4. Scotweigh integration for sales data
5. Security hardening: role-based DB access, audit trail
6. Read-only AI agent for querying inventory
7. Write-capable agent actions, gated by human confirmation