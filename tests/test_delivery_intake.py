from datetime import date
from decimal import Decimal

from services.delivery_intake import create_delivery_with_lot
from services.lots import list_lots
from services.suppliers import create_supplier


def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


def test_create_delivery_with_lot_creates_both(session):
    supplier = _make_supplier(session)

    delivery = create_delivery_with_lot(
        session,
        supplier_id=supplier.id,
        delivery_date=date(2026, 7, 16),
        description="Beef sides",
        weight_received=Decimal("120.5"),
    )

    assert delivery.id is not None
    assert delivery.supplier_id == supplier.id
    assert delivery.description == "Beef sides"
    assert delivery.weight_received == Decimal("120.5")

    lots = list_lots(session, delivery_id=delivery.id)
    assert len(lots) == 1
    lot = lots[0]
    assert lot.delivery_id == delivery.id
    assert lot.item_name == "Beef sides"
    assert lot.original_quantity == Decimal("120.5")
    assert lot.quantity_on_hand == Decimal("120.5")
    assert lot.active is True
