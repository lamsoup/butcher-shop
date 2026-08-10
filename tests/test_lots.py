from datetime import date
from decimal import Decimal

import pytest

from models import Delivery, ProductType
from services.breakdown_events import create_breakdown_event
from services.lots import (
    create_lot,
    list_lots,
    list_lots_with_context,
    list_stock_summary,
)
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
    assert row["product"].name == "Beef"
    assert row["delivery_date"] == delivery.date
    assert row["supplier_name"] == "Acme Meats"


def test_list_lots_with_context_traces_breakdown_lot_to_single_origin(session):
    supplier = _make_supplier(session, name="Acme Meats")
    whole = _make_product(session, name="Whole Chicken", product_code=4006)
    breast = _make_product(session, name="Chicken Breast", product_code=4007)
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
                "weight": Decimal("15"),
                "expiration_date": date(2026, 7, 24),
            }
        ],
    )

    rows = list_lots_with_context(session)
    output_row = next(row for row in rows if row["product"].name == "Chicken Breast")

    assert output_row["supplier_name"] == "Acme Meats"
    assert output_row["delivery_date"] == delivery.date


def test_list_lots_with_context_shows_multiple_when_sources_differ(session):
    supplier_a = _make_supplier(session, name="Acme Meats")
    supplier_b = _make_supplier(session, name="Best Butchers")
    whole = _make_product(session, name="Whole Chicken", product_code=4008)
    breast = _make_product(session, name="Chicken Breast", product_code=4009)
    delivery_a = _make_delivery(session, supplier_a.id, whole.id)
    delivery_b = _make_delivery(session, supplier_b.id, whole.id)
    create_lot(
        session,
        delivery_id=delivery_a.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 20),
        original_quantity=Decimal("10"),
    )
    create_lot(
        session,
        delivery_id=delivery_b.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("10"),
    )

    # requesting 15kg spans both lots (10 from the soonest-expiring, 5 from the other)
    create_breakdown_event(
        session,
        breakdown_date=date(2026, 7, 17),
        product_id=whole.id,
        requested_quantity=Decimal("15"),
        output_items=[
            {
                "product_id": breast.id,
                "weight": Decimal("10"),
                "expiration_date": date(2026, 7, 24),
            }
        ],
    )

    rows = list_lots_with_context(session)
    output_row = next(row for row in rows if row["product"].name == "Chicken Breast")

    assert output_row["supplier_name"] == "Multiple"
    assert output_row["delivery_date"] == "Multiple"


def test_list_lots_with_context_shows_from_breakdown_for_second_generation_lot(
    session,
):
    supplier = _make_supplier(session, name="Acme Meats")
    whole = _make_product(session, name="Whole Chicken", product_code=4010)
    breast = _make_product(session, name="Chicken Breast", product_code=4011)
    tenders = _make_product(session, name="Chicken Tenders", product_code=4012)
    delivery = _make_delivery(session, supplier.id, whole.id)
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )

    # first generation: whole chicken -> breast
    create_breakdown_event(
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
    # second generation: breast -> tenders, source lot has no Delivery of its own
    create_breakdown_event(
        session,
        breakdown_date=date(2026, 7, 18),
        product_id=breast.id,
        requested_quantity=Decimal("15"),
        output_items=[
            {
                "product_id": tenders.id,
                "weight": Decimal("10"),
                "expiration_date": date(2026, 7, 23),
            }
        ],
    )

    rows = list_lots_with_context(session)
    output_row = next(row for row in rows if row["product"].name == "Chicken Tenders")

    assert output_row["supplier_name"] == "from breakdown"
    assert output_row["delivery_date"] is None


def test_list_stock_summary_sums_across_delivery_and_breakdown_derived_lots(session):
    supplier = _make_supplier(session, name="Acme Meats")
    whole = _make_product(session, name="Whole Chicken", product_code=4013)
    breast = _make_product(session, name="Chicken Breast", product_code=4014)
    delivery = _make_delivery(session, supplier.id, whole.id)
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 26),
        original_quantity=Decimal("50"),
    )
    # a second, separately-delivered lot of the same product
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=whole.id,
        expiration_date=date(2026, 7, 28),
        original_quantity=Decimal("10"),
    )
    create_breakdown_event(
        session,
        breakdown_date=date(2026, 7, 17),
        product_id=whole.id,
        requested_quantity=Decimal("5"),
        output_items=[
            {
                "product_id": breast.id,
                "weight": Decimal("4"),
                "expiration_date": date(2026, 7, 24),
            }
        ],
    )

    rows = list_stock_summary(session, today=date(2026, 7, 17))
    totals = {row.name: row.total_quantity for row in rows}

    # 50 + 10 delivered, minus 5 drawn down by the breakdown = 55 remaining
    assert totals["Whole Chicken"] == Decimal("55")
    assert totals["Chicken Breast"] == Decimal("4")


def test_list_stock_summary_excludes_expired_lots(session):
    supplier = _make_supplier(session, name="Acme Meats")
    product = _make_product(session, name="Beef", product_code=4015)
    delivery = _make_delivery(session, supplier.id, product.id)
    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product.id,
        expiration_date=date(2026, 7, 10),
        original_quantity=Decimal("50"),
    )

    rows = list_stock_summary(session, today=date(2026, 7, 17))

    assert rows == []
