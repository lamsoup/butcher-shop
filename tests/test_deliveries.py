from datetime import date
from decimal import Decimal

from models import ProductType
from services.deliveries import (
    archive_delivery,
    create_delivery,
    list_deliveries,
    update_delivery,
)
from services.lots import list_lots
from services.products import create_product
from services.suppliers import create_supplier


# shared test fixture, most delivery tests need a supplier to attach to
def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


# product_code is unique, so tests that need two products must pass different codes
def _make_product(session, product_code=2000):
    return create_product(
        session,
        name="Beef Sides",
        product_code=product_code,
        product_type=ProductType.BEEF,
        default_shelf_life_days=10,
    )


def test_create_delivery(session):
    supplier = _make_supplier(session)
    product = _make_product(session)

    delivery = create_delivery(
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
    assert delivery.active is True

    lots = list_lots(session, delivery_id=delivery.id)
    assert len(lots) == 1
    assert lots[0].product_id == product.id
    assert lots[0].expiration_date == date(2026, 7, 26)
    assert lots[0].original_quantity == lots[0].quantity_on_hand == Decimal("120.5")


def test_list_deliveries_returns_only_active(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    active = create_delivery(
        session,
        supplier_id=supplier.id,
        product_id=product.id,
        delivery_date=date(2026, 7, 16),
        description="Beef",
        weight_received=Decimal("50"),
        expiration_date=date(2026, 7, 26),
    )
    inactive = create_delivery(
        session,
        supplier_id=supplier.id,
        product_id=product.id,
        delivery_date=date(2026, 7, 15),
        description="Pork",
        weight_received=Decimal("30"),
        expiration_date=date(2026, 7, 25),
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    deliveries = list_deliveries(session)

    assert active in deliveries
    assert inactive not in deliveries


def test_update_delivery(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    other_product = _make_product(session, product_code=2001)
    delivery = create_delivery(
        session,
        supplier_id=supplier.id,
        product_id=product.id,
        delivery_date=date(2026, 7, 16),
        description="Beef",
        weight_received=Decimal("50"),
        expiration_date=date(2026, 7, 26),
    )

    updated = update_delivery(
        session,
        delivery.id,
        supplier_id=supplier.id,
        product_id=other_product.id,
        delivery_date=date(2026, 7, 17),
        description="Pork",
        weight_received=Decimal("30"),
    )

    assert updated.id == delivery.id
    assert updated.product_id == other_product.id
    assert updated.date == date(2026, 7, 17)
    assert updated.description == "Pork"
    assert updated.weight_received == Decimal("30")


def test_archive_delivery(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = create_delivery(
        session,
        supplier_id=supplier.id,
        product_id=product.id,
        delivery_date=date(2026, 7, 16),
        description="Beef",
        weight_received=Decimal("50"),
        expiration_date=date(2026, 7, 26),
    )

    archived = archive_delivery(session, delivery.id)

    assert archived.active is False
    assert archived not in list_deliveries(session)
