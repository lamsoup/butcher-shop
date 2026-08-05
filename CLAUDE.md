## What this is

Phase 1 of a butcher shop inventory system. This Phase does one thing: track suppliers and the deliveries they make.

Phase 2 of the butcher shop inventory system. This phase adds Lot tracking, tied to
deliveries, so current stock can be tracked.

Phase 3 of the butcher shop inventory system adds yield/waste/FEFO logic. This is
being delivered in three staged PRs. PR 1 (done) adds a `Product` table as the
canonical identity for sellable items, and links `Delivery`/`Lot` to it, replacing
free-text item names as the source of truth. PR 2 and PR 3 (breakdown events, FEFO
draw-down, and a product-level stock summary page) are still ahead — see Roadmap.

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
- A `lots` table, tied 1:1 to `deliveries` — created automatically alongside each
  delivery item, with create/list only (no update/archive yet)
- The delivery form supports submitting multiple items from one visit at once, each
  with its own product selection, becoming its own separate delivery/lot pair
- A stock view page showing current active lots

Don't build:
- Sub-cuts, transformations, waste tracking, yield %, FEFO logic, breakdown events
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
  delivery_id -> Delivery.id - FOREIGN KEY, INT (1:1)
  product_id -> Product.id - FOREIGN KEY, INT (copied from the linked Delivery's
    product_id at creation time)
  expiration_date - DATE (pre-filled from Product.default_shelf_life_days +
    delivery date, user-editable)
  original_quantity - NUMERIC - KG (set to the linked Delivery's weight_received
    at creation time, then never changed)
  quantity_on_hand - NUMERIC - KG
  active - BOOLEAN, DEFAULT true
```

## Layout

- `/` — home page with navigation to suppliers, products, deliveries, and stock
- `/suppliers` — list, create, edit, and archive suppliers
- `/products` — list, create, edit, and archive products
- `/deliveries` — list, create, edit, and archive deliveries (each linked to a
  supplier and a product); supports submitting multiple items from one visit at once
- `/stock` — read-only view of current active lots (item, supplier, delivery date,
  original and remaining quantity)

## Roadmap (not being built yet — for orientation only)

1. Yield/breakdown logic, waste categories, FEFO. The `Product` table and the
   `Delivery`/`Lot` schema changes this depends on are already built (see Schema
   above) — what's left is breakdown events and FEFO draw-down.

   Changes to `Lot`: `delivery_id` becomes nullable, since breakdown-derived lots
   don't have a `Delivery` — they trace back through a `BreakdownEvent` instead (see
   `breakdown_event_id` below). This nullability change lands together with
   `breakdown_event_id` in the same migration, not before.

   Breakdown itself is modeled as two new tables:
   ```
   BreakdownEvent
     id - PRIMARY KEY, INT
     date - DATE

   BreakdownEventSource
     id - PRIMARY KEY, INT
     breakdown_event_id -> BreakdownEvent.id - FOREIGN KEY, INT
     source_lot_id -> Lot.id - FOREIGN KEY, INT
     quantity_taken - NUMERIC - KG
   ```
   `Lot` also gets: `breakdown_event_id -> BreakdownEvent.id - FOREIGN KEY, INT,
   NULLABLE` (set on breakdown-derived lots instead of `delivery_id`).

   How breakdown works: the user specifies a product and an amount to break down
   (not a specific lot instance) — the system automatically resolves which lot(s) to
   actually draw from via FEFO (oldest/soonest-expiring first), recording one
   `BreakdownEventSource` row per lot drawn from. This lets a single breakdown event
   span multiple source lots when one alone doesn't cover the requested amount, while
   preserving full traceability. Draw-down is partial — the source lot's
   `quantity_on_hand` is only reduced by the amount taken, not zeroed out; any
   remaining stock stays sellable as-is.

   FEFO eligibility and edge cases (decided, not yet built):
   - Lots past their `expiration_date` with `quantity_on_hand > 0` are excluded from
     FEFO auto-selection and should be flagged (e.g. surfaced in the UI/stock view)
     rather than silently skipped.
   - If the requested breakdown amount exceeds total available (non-expired) stock
     for that product, the whole breakdown is rejected up front — validated before
     creating anything, no partial fulfillment and no negative `quantity_on_hand`.

   The breakdown form itself has repeatable output rows (same pattern as the
   multi-item delivery form), each with its own `Product` selection and weight,
   since breakdown output is usually a different product than the input (e.g. a
   whole chicken becomes breast/legs/wings). Each row becomes a new `Lot`, linked to
   the `BreakdownEvent` via `breakdown_event_id`.

   Waste, for now, is just a derived number — `quantity_used` (sum of that event's
   `BreakdownEventSource.quantity_taken`) minus the sum of the output lots' weights —
   with no dedicated storage or data entry. Categorizing *why* material was lost
   (bone vs. spoilage vs. trim, etc.) is intentionally deferred to a later pass, to
   avoid growing this phase too large at once.

   A new stock summary page (alongside the existing `/stock/`, not replacing it)
   groups and sums `quantity_on_hand` by `product_id`, computed at view time — giving
   an at-a-glance product total (e.g. "Chicken Breast — 16kg") without losing the
   underlying per-batch traceability that `/stock/` already provides.

   Units stay weight-based (KG) throughout — no unit-count tracking (e.g. "8 birds")
   yet; that's deferred to later in the project.
2. Scotweigh integration for sales data
3. Security hardening: role-based DB access, audit trail
4. Read-only AI agent for querying inventory
5. Write-capable agent actions, gated by human confirmation