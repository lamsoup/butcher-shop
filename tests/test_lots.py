from datetime import date
from decimal import Decimal

from models import Delivery
from services.lots import create_lot, list_lots, list_lots_with_context
from services.suppliers import create_supplier


def _make_supplier(session, name="Acme Meats"):
    return create_supplier(
        session,
        name=name,
        contact_email=f"{name.lower().replace(' ', '')}@example.com",
        contact_number="01234567890",
    )


def _make_delivery(session, supplier_id, description="Beef sides"):
    # Inserted directly (bypassing services.deliveries.create_delivery) so these
    # tests exercise Lot operations in isolation, unaffected by create_delivery's
    # automatic paired-Lot creation.
    delivery = Delivery(
        supplier_id=supplier_id,
        date=date(2026, 7, 16),
        description=description,
        weight_received=Decimal("50"),
    )
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def test_create_lot(session):
    supplier = _make_supplier(session)
    delivery = _make_delivery(session, supplier.id)

    lot = create_lot(
        session,
        delivery_id=delivery.id,
        item_name=delivery.description,
        original_quantity=delivery.weight_received,
    )

    assert lot.id is not None
    assert lot.delivery_id == delivery.id
    assert lot.item_name == "Beef sides"
    assert lot.quantity_on_hand == lot.original_quantity == Decimal("50")
    assert lot.active is True


def test_list_lots_returns_only_active(session):
    supplier = _make_supplier(session)
    delivery = _make_delivery(session, supplier.id)

    active = create_lot(
        session, delivery_id=delivery.id, item_name="Beef", original_quantity=Decimal("50")
    )
    inactive = create_lot(
        session, delivery_id=delivery.id, item_name="Pork", original_quantity=Decimal("30")
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    lots = list_lots(session)

    assert active in lots
    assert inactive not in lots


def test_list_lots_filters_by_delivery_id(session):
    supplier = _make_supplier(session)
    delivery_a = _make_delivery(session, supplier.id, description="Beef")
    delivery_b = _make_delivery(session, supplier.id, description="Pork")

    lot_a = create_lot(
        session, delivery_id=delivery_a.id, item_name="Beef", original_quantity=Decimal("50")
    )
    lot_b = create_lot(
        session, delivery_id=delivery_b.id, item_name="Pork", original_quantity=Decimal("30")
    )

    lots = list_lots(session, delivery_id=delivery_a.id)

    assert lots == [lot_a]
    assert lot_b not in lots


def test_list_lots_filters_by_supplier_id(session):
    supplier_a = _make_supplier(session, name="Acme Meats")
    supplier_b = _make_supplier(session, name="Best Butchers")
    delivery_a = _make_delivery(session, supplier_a.id, description="Beef")
    delivery_b = _make_delivery(session, supplier_b.id, description="Pork")

    lot_a = create_lot(
        session, delivery_id=delivery_a.id, item_name="Beef", original_quantity=Decimal("50")
    )
    lot_b = create_lot(
        session, delivery_id=delivery_b.id, item_name="Pork", original_quantity=Decimal("30")
    )

    lots = list_lots(session, supplier_id=supplier_a.id)

    assert lots == [lot_a]
    assert lot_b not in lots


def test_list_lots_with_context_includes_delivery_and_supplier(session):
    supplier = _make_supplier(session, name="Acme Meats")
    delivery = _make_delivery(session, supplier.id, description="Beef")
    create_lot(
        session, delivery_id=delivery.id, item_name="Beef", original_quantity=Decimal("50")
    )

    rows = list_lots_with_context(session)

    assert len(rows) == 1
    row = rows[0]
    assert row.Lot.item_name == "Beef"
    assert row.Delivery.id == delivery.id
    assert row.Supplier.name == "Acme Meats"
