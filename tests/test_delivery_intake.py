from datetime import date
from decimal import Decimal

from models import ProductType
from services.delivery_intake import create_delivery_with_lot
from services.lots import list_lots
from services.products import create_product
from services.suppliers import create_supplier


# shared test fixtures for the one integration test below
def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


def _make_product(session):
    return create_product(
        session,
        name="Beef Sides",
        product_code=3000,
        product_type=ProductType.BEEF,
        default_shelf_life_days=10,
    )


def test_create_delivery_with_lot_creates_both(session):
    supplier = _make_supplier(session)
    product = _make_product(session)

    delivery = create_delivery_with_lot(
        session,
        supplier_id=supplier.id,
        product_id=product.id,
        delivery_date=date(2026, 7, 16),
        description="Beef sides",
        weight_received=Decimal("120.5"),
        expiration_date=date(2026, 7, 26),
    )

    assert delivery.id is not None
    assert delivery.supplier_id == supplier.id
    assert delivery.product_id == product.id
    assert delivery.description == "Beef sides"
    assert delivery.weight_received == Decimal("120.5")

    lots = list_lots(session, delivery_id=delivery.id)
    assert len(lots) == 1
    lot = lots[0]
    assert lot.delivery_id == delivery.id
    assert lot.product_id == product.id
    assert lot.expiration_date == date(2026, 7, 26)
    assert lot.original_quantity == Decimal("120.5")
    assert lot.quantity_on_hand == Decimal("120.5")
    assert lot.active is True
