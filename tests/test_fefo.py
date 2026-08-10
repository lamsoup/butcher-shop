from datetime import date
from decimal import Decimal

import pytest

from models import Delivery, ProductType
from services.fefo import InsufficientStockError, resolve_fefo_sources
from services.lots import create_lot
from services.products import create_product
from services.suppliers import create_supplier


def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


def _make_product(session, product_code=5000):
    return create_product(
        session,
        name="Whole Chicken",
        product_code=product_code,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=10,
    )


def _make_delivery(session, supplier_id, product_id):
    delivery = Delivery(
        supplier_id=supplier_id,
        product_id=product_id,
        date=date(2026, 7, 16),
        description=None,
        weight_received=Decimal("50"),
    )
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def test_resolve_fefo_sources_single_lot_covers_request(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)
    lot = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )

    sources = resolve_fefo_sources(
        session, product.id, Decimal("20"), as_of=date(2026, 7, 17)
    )

    assert sources == [(lot, Decimal("20"))]


def test_resolve_fefo_sources_draws_soonest_expiring_first(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)
    soon = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 20),
        original_quantity=Decimal("10"),
    )
    later = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 30),
        original_quantity=Decimal("10"),
    )

    # 15kg requested: all 10 from the soonest-expiring lot, 5 from the other
    sources = resolve_fefo_sources(
        session, product.id, Decimal("15"), as_of=date(2026, 7, 17)
    )

    assert sources == [(soon, Decimal("10")), (later, Decimal("5"))]


def test_resolve_fefo_sources_excludes_expired_lots(session):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 10),  # already expired as of as_of below
        original_quantity=Decimal("50"),
    )

    with pytest.raises(InsufficientStockError):
        resolve_fefo_sources(session, product.id, Decimal("5"), as_of=date(2026, 7, 17))


def test_resolve_fefo_sources_raises_before_any_state_changes_when_insufficient(
    session,
):
    supplier = _make_supplier(session)
    product = _make_product(session)
    delivery = _make_delivery(session, supplier.id, product.id)
    lot = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("10"),
    )

    with pytest.raises(InsufficientStockError):
        resolve_fefo_sources(
            session, product.id, Decimal("50"), as_of=date(2026, 7, 17)
        )

    # confirms resolve_fefo_sources itself never mutates state on failure
    assert lot.quantity_on_hand == Decimal("10")
