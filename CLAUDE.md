## What this is

Phase 1 of a butcher shop inventory system. This Phase does one thing: track suppliers and the deliveries they make.

Phase 2 of the butcher shop inventory system. This phase adds Lot tracking - see Roadmap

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
- A `suppliers` table with full CRUD (create, list, update, and archive via the
  `active` flag)
- A `deliveries` table, each linked to one supplier, with full CRUD (create, list,
  update, and archive via the `active` flag)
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

- `/` — home page with navigation to suppliers and deliveries
- `/suppliers` — list, create, edit, and archive suppliers
- `/deliveries` — list, create, edit, and archive deliveries (each linked to a supplier)

## Roadmap (not being built yet — for orientation only)

1. Add `Lot`, tied 1:1 to `Delivery`; basic inventory quantities. The delivery form
   should let a user submit multiple items from a single visit at once (via a dynamic
   "add another item" control), sharing one date/supplier — each item still becomes
   its own separate `Delivery`/`Lot` pair under the hood, preserving the 1:1 mapping.
   Draft schema:
   ```
   Lot
     id - PRIMARY KEY, INT
     delivery_id -> Delivery.id - FOREIGN KEY, INT
     item_name - VARCHAR(255)
     original_quantity - NUMERIC - KG (set to the linked Delivery's weight_received
       at creation time, then never changed)
     quantity_on_hand - NUMERIC - KG
     active - BOOLEAN, DEFAULT true
   ```
   Lot creation is automatic — each Delivery item, when created, creates its paired
   Lot in the same operation. Delivery and Lot lifecycles are independent: archiving
   one does not archive the other. Delivery exists to record what came in; Lot exists
   to track current stock. A page to view current stock (active Lots and their
   quantity_on_hand) will also be needed.
2. Yield/breakdown logic, waste categories, FEFO
3. Scotweigh integration for sales data
4. Security hardening: role-based DB access, audit trail
5. Read-only AI agent for querying inventory
6. Write-capable agent actions, gated by human confirmation