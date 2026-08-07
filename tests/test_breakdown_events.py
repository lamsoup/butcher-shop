from datetime import date
from decimal import Decimal

import pytest

from models import Delivery, ProductType
from services.breakdown_events import (
    create_breakdown_event,
    list_breakdown_events_with_context,
)
from services.fefo import InsufficientStockError
from services.lots import create_lot, list_lots
from services.products import create_product
from services.suppliers import create_supplier


def _make_supplier(session):
    return create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )


def _make_product(session, name, product_code):
    return create_product(
        session,
        name=name,
        product_code=product_code,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=10,
    )


def _make_delivery(session, supplier_id, product_id, weight=Decimal("50")):
    delivery = Delivery(
        supplier_id=supplier_id,
        product_id=product_id,
        date=date(2026, 7, 16),
        description=None,
        weight_received=weight,
    )
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def test_create_breakdown_event_draws_down_source_and_creates_output_lots(session):
    supplier = _make_supplier(session)
    whole = _make_product(session, "Whole Chicken", 6000)
    breast = _make_product(session, "Chicken Breast", 6001)
    delivery = _make_delivery(session, supplier.id, whole.id)

    source_lot = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )

    event = create_breakdown_event(
        session,
        breakdown_date=date(2026, 7, 17),
        product_id=whole.id,
        requested_quantity=Decimal("20"),
        output_items=[
            {
                "product_id": breast.id,
                "weight": Decimal("15"),
                "expiration_date": date(2026, 7, 24),
            }
        ],
    )

    assert event.id is not None
    assert event.date == date(2026, 7, 17)

    # partial draw-down: only the requested 20kg comes off, remainder stays sellable
    session.refresh(source_lot)
    assert source_lot.quantity_on_hand == Decimal("30")

    output_lots = [lot for lot in list_lots(session) if lot.product_id == breast.id]
    assert len(output_lots) == 1
    output_lot = output_lots[0]
    assert output_lot.breakdown_event_id == event.id
    assert output_lot.delivery_id is None
    assert output_lot.original_quantity == output_lot.quantity_on_hand == Decimal("15")


def test_create_breakdown_event_rejects_insufficient_stock(session):
    supplier = _make_supplier(session)
    whole = _make_product(session, "Whole Chicken", 6002)
    breast = _make_product(session, "Chicken Breast", 6003)
    delivery = _make_delivery(session, supplier.id, whole.id, weight=Decimal("10"))

    source_lot = create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("10"),
    )

    with pytest.raises(InsufficientStockError):
        create_breakdown_event(
            session,
            breakdown_date=date(2026, 7, 17),
            product_id=whole.id,
            requested_quantity=Decimal("50"),
            output_items=[
                {
                    "product_id": breast.id,
                    "weight": Decimal("40"),
                    "expiration_date": date(2026, 7, 24),
                }
            ],
        )

    # nothing should have been created or drawn down
    session.refresh(source_lot)
    assert source_lot.quantity_on_hand == Decimal("10")
    assert list_breakdown_events_with_context(session) == []


def test_list_breakdown_events_with_context_computes_waste(session):
    supplier = _make_supplier(session)
    whole = _make_product(session, "Whole Chicken", 6004)
    breast = _make_product(session, "Chicken Breast", 6005)
    wings = _make_product(session, "Chicken Wings", 6006)
    delivery = _make_delivery(session, supplier.id, whole.id)

    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )

    create_breakdown_event(
        session,
        breakdown_date=date(2026, 7, 17),
        product_id=whole.id,
        requested_quantity=Decimal("20"),
        output_items=[
            {
                "product_id": breast.id,
                "weight": Decimal("12"),
                "expiration_date": date(2026, 7, 24),
            },
            {
                "product_id": wings.id,
                "weight": Decimal("5"),
                "expiration_date": date(2026, 7, 24),
            },
        ],
    )

    rows = list_breakdown_events_with_context(session)

    assert len(rows) == 1
    row = rows[0]
    assert row["input_product"].name == "Whole Chicken"
    assert row["quantity_used"] == Decimal("20")
    # 20kg used, 12 + 5 = 17kg of output -> 3kg waste
    assert row["waste"] == Decimal("3")
