## What this is

Phase 1 of a butcher shop inventory system. This Phase does one thing: track suppliers and the deliveries they make.

Phase 2 of the butcher shop inventory system. This phase adds Lot tracking, tied to
deliveries, so current stock can be tracked.

Phase 3 of the butcher shop inventory system adds yield/waste/FEFO logic. It was
delivered in three staged PRs, all done. PR 1 adds a `Product` table as the
canonical identity for sellable items, and links `Delivery`/`Lot` to it, replacing
free-text item names as the source of truth. PR 2 adds `BreakdownEvent`/
`BreakdownEventSource` and FEFO draw-down — breaking a product down into one or
more output products, automatically drawing from the soonest-expiring stock. PR 3
adds a product-level stock summary page, grouping and summing quantity on hand by
product alongside the existing per-batch `/stock/` view. Phase 3 is complete.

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
- A `products` table with full CRUD (create, list, update, and archive via the
  `active` flag) — the canonical identity for sellable items
- A `deliveries` table, each linked to one supplier and one product, with full CRUD
  (create, list, update, and archive via the `active` flag)
- A minimal form/page for suppliers, products, and deliveries
- A `lots` table, created automatically alongside each delivery item or breakdown
  output item, with create/list only (no update/archive yet)
- The delivery form supports submitting multiple items from one visit at once, each
  with its own product selection, becoming its own separate delivery/lot pair
- A stock view page showing current active lots (delivery- and breakdown-derived),
  flagging any that are past their expiration date but still have stock on hand
- `breakdown_events`/`breakdown_event_sources` tables — breaking a product down into
  one or more output products, drawing from source lots via FEFO
- A breakdown form/page: pick a product + amount to break down, plus repeatable
  output rows (product + weight), with a review step showing which lot(s) FEFO will
  draw from before committing
- A breakdowns list page showing each event's input product, quantity used, and
  derived waste
- A product-level stock summary page (alongside `/stock/`, not replacing it)
  grouping and summing `quantity_on_hand` by product, excluding expired lots from
  the total (shown separately instead)

Don't build:
- Waste categorization (why material was lost — bone, spoilage, trim, etc.) or a
  stored/computed yield % field — waste stays a simple derived number for now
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

Product
  id - PRIMARY KEY, INT
  name - VARCHAR(255)
  product_code - INT, UNIQUE, required (matches the shop's existing product codes;
    manually entered, not system-generated)
  product_type - ENUM (BEEF, CHICKEN, PORK, LAMB, OTHER MEAT, BACON/SAUSAGES, MISC)
  default_shelf_life_days - INT, required (used to pre-fill a new Lot's
    expiration_date at delivery intake; user can override the computed date)
  active - BOOLEAN, DEFAULT true

Delivery
  id - PRIMARY KEY, INT
  supplier_id -> Supplier.id - FOREIGN KEY, INT
  product_id -> Product.id - FOREIGN KEY, INT (the real item identifier, selected
    via dropdown at intake)
  date - DATE
  description - VARCHAR(255), OPTIONAL (supplementary note, e.g. "extra lean",
    "bone-in" — no longer the primary identifier)
  weight_received - NUMERIC - KG
  active - BOOLEAN, DEFAULT true

Lot
  id - PRIMARY KEY, INT
  delivery_id -> Delivery.id - FOREIGN KEY, INT, NULLABLE
  breakdown_event_id -> BreakdownEvent.id - FOREIGN KEY, INT, NULLABLE
    (exactly one of delivery_id/breakdown_event_id is set, enforced in
    application code — see services/lots.py:create_lot)
  product_id -> Product.id - FOREIGN KEY, INT (copied from the linked Delivery's
    product_id, or set directly for breakdown output)
  expiration_date - DATE (pre-filled from Product.default_shelf_life_days +
    delivery/breakdown date, user-editable)
  original_quantity - NUMERIC - KG (set once at creation, then never changed)
  quantity_on_hand - NUMERIC - KG
  active - BOOLEAN, DEFAULT true

BreakdownEvent
  id - PRIMARY KEY, INT
  date - DATE

BreakdownEventSource
  id - PRIMARY KEY, INT
  breakdown_event_id -> BreakdownEvent.id - FOREIGN KEY, INT
  source_lot_id -> Lot.id - FOREIGN KEY, INT
  quantity_taken - NUMERIC - KG (amount drawn from this lot; the lot's
    quantity_on_hand is reduced by this amount, not zeroed out)
```

## Layout

- `/` — home page with navigation to suppliers, products, deliveries, and stock
- `/suppliers` — list, create, edit, and archive suppliers
- `/products` — list, create, edit, and archive products
- `/deliveries` — list, create, edit, and archive deliveries (each linked to a
  supplier and a product); supports submitting multiple items from one visit at once
- `/breakdowns` — list breakdown events; create a new one by picking a product +
  amount to break down and one or more output items, with a review step showing
  which lot(s) FEFO will draw from before it's committed
- `/stock` — read-only view of current active lots (item, supplier, delivery date,
  original and remaining quantity), including breakdown-derived lots; flags lots
  that are past their expiration date but still have stock on hand
- `/stock/summary` — product-level totals (quantity on hand summed per product),
  excluding expired lots from the sum; links back and forth with `/stock/`

## Roadmap (not being built yet — for orientation only)

Phase 3 (yield/waste/FEFO, see above) is complete. Units stay weight-based (KG)
throughout — no unit-count tracking (e.g. "8 birds") yet; that's deferred to later
in the project.

1. Scotweigh integration for sales data
2. Security hardening: role-based DB access, audit trail
3. Read-only AI agent for querying inventory
4. Write-capable agent actions, gated by human confirmation