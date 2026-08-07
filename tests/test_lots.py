from datetime import date
from decimal import Decimal

import pytest

from models import Delivery, ProductType
from services.lots import create_lot, list_lots, list_lots_with_context
from services.products import create_product
from services.suppliers import create_supplier


# name is a param since some tests need two distinct suppliers
def _make_supplier(session, name="Acme Meats"):
    return create_supplier(
        session,
        name=name,
        contact_email=f"{name.lower().replace(' ', '')}@example.com",
        contact_number="01234567890",
    )


# name/product_code are params since some tests need two distinct products
def _make_product(session, name="Beef Sides", product_code=4000):
    return create_product(
        session,
        name=name,
        product_code=product_code,
        product_type=ProductType.BEEF,
        default_shelf_life_days=10,
    )


def _make_delivery(session, supplier_id, product_id):
    # inserted directly, not via create_delivery, so it doesn't also auto-create a lot
    delivery = Delivery(
        supplier_id=supplier_id,
        product_id=product_id,
        date=date(2026, 7, 16),
        description="Beef sides",
        weight_received=Decimal("50"),
    )
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def test_create_lot(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)

    lot = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=delivery.weight_received,
    )

    assert lot.id is not None
    assert lot.delivery_id == delivery.id
    assert lot.product_id == product.id
    assert lot.expiration_date == date(2026, 7, 26)
    assert lot.quantity_on_hand == lot.original_quantity == Decimal("50")
    assert lot.active is True


def test_create_lot_requires_exactly_one_of_delivery_or_breakdown_event(session):
    product = _make_product(session)

    with pytest.raises(ValueError):
        create_lot(
            session,
            product_id=product.id,
            expiration_date=date(2026, 7, 26),
            original_quantity=Decimal("50"),
        )

    with pytest.raises(ValueError):
        create_lot(
            session,
            product_id=product.id,
            expiration_date=date(2026, 7, 26),
            original_quantity=Decimal("50"),
            delivery_id=1,
            breakdown_event_id=1,
        )


def test_list_lots_returns_only_active(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)

    active = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )
    inactive = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("30"),
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    lots = list_lots(session)

    assert active in lots
    assert inactive not in lots


def test_list_lots_filters_by_delivery_id(session):
    supplier = _make_supplier(session)
    product_beef = _make_product(session, name="Beef", product_code=4001)
    product_pork = _make_product(session, name="Pork", product_code=4002)
    delivery_a = _make_delivery(session, supplier.id, product_beef.id)
    delivery_b = _make_delivery(session, supplier.id, product_pork.id)

    lot_a = create_lot(
        session,
        delivery_id=delivery_a.id,
        product_id=product_beef.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )
    lot_b = create_lot(
        session,
        delivery_id=delivery_b.id,
        product_id=product_pork.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("30"),
    )

    lots = list_lots(session, delivery_id=delivery_a.id)

    assert lots == [lot_a]
    assert lot_b not in lots


def test_list_lots_filters_by_supplier_id(session):
    supplier_a = _make_supplier(session, name="Acme Meats")
    supplier_b = _make_supplier(session, name="Best Butchers")
    product_beef = _make_product(session, name="Beef", product_code=4003)
    product_pork = _make_product(session, name="Pork", product_code=4004)
    delivery_a = _make_delivery(session, supplier_a.id, product_beef.id)
    delivery_b = _make_delivery(session, supplier_b.id, product_pork.id)

    lot_a = create_lot(
        session,
        delivery_id=delivery_a.id,
        product_id=product_beef.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )
    lot_b = create_lot(
        session,
        delivery_id=delivery_b.id,
        product_id=product_pork.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("30"),
    )

    lots = list_lots(session, supplier_id=supplier_a.id)

    assert lots == [lot_a]
    assert lot_b not in lots


def test_list_lots_with_context_includes_delivery_supplier_and_product(session):
    supplier = _make_supplier(session, name="Acme Meats")
    product = _make_product(session, name="Beef", product_code=4005)
    delivery = _make_delivery(session, supplier.id, product.id)
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )

    rows = list_lots_with_context(session)

    assert len(rows) == 1
    row = rows[0]
    assert row.Product.name == "Beef"
    assert row.Delivery.id == delivery.id
    assert row.Supplier.name == "Acme Meats"
