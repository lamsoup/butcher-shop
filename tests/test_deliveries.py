from datetime import date
from decimal import Decimal

from services.deliveries import create_delivery, list_deliveries
from services.suppliers import create_supplier


def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


def test_create_delivery(session):
    supplier = _make_supplier(session)

    delivery = create_delivery(
        session,
        supplier_id=supplier.id,
        delivery_date=date(2026, 7, 16),
        description="Beef sides",
        weight_received=Decimal("120.5"),
    )

    assert delivery.id is not None
    assert delivery.supplier_id == supplier.id
    assert delivery.active is True


def test_list_deliveries_returns_only_active(session):
    supplier = _make_supplier(session)
    active = create_delivery(
        session,
        supplier_id=supplier.id,
        delivery_date=date(2026, 7, 16),
        description="Beef",
        weight_received=Decimal("50"),
    )
    inactive = create_delivery(
        session,
        supplier_id=supplier.id,
        delivery_date=date(2026, 7, 15),
        description="Pork",
        weight_received=Decimal("30"),
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    deliveries = list_deliveries(session)

    assert active in deliveries
    assert inactive not in deliveries
