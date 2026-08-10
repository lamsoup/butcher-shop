from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Session, func, select

from models import BreakdownEventSource, Delivery, Lot, Product, Supplier


# creates a lot for either a delivery item or a breakdown output row
def create_lot(
    session: Session,
    product_id: int,
    expiration_date: date_,
    original_quantity: Decimal,
    delivery_id: Optional[int] = None,
    breakdown_event_id: Optional[int] = None,
    commit: bool = True,
) -> Lot:
    if (delivery_id is None) == (breakdown_event_id is None):
        raise ValueError(
            "exactly one of delivery_id or breakdown_event_id must be set"
        )
    lot = Lot(
        delivery_id=delivery_id,
        breakdown_event_id=breakdown_event_id,
        product_id=product_id,
        expiration_date=expiration_date,
        original_quantity=original_quantity,
        quantity_on_hand=original_quantity,
    )
    session.add(lot)
    if commit:
        session.commit()
        session.refresh(lot)
    else:
        # commit=False: flush only, delivery_intake/breakdown_events commits together
        session.flush()
    return lot


# lists active lots, optionally narrowed to one delivery or one supplier
def list_lots(
    session: Session,
    delivery_id: int | None = None,
    supplier_id: int | None = None,
) -> list[Lot]:
    query = select(Lot).where(Lot.active == True)
    if delivery_id is not None:
        query = query.where(Lot.delivery_id == delivery_id)
    if supplier_id is not None:
        # join through Delivery since Lot has no supplier_id of its own
        query = query.join(Delivery, Lot.delivery_id == Delivery.id).where(
            Delivery.supplier_id == supplier_id
        )
    return session.exec(query).all()


# one source lot's origin: either its own delivery, or (if it's itself
# breakdown-derived) a plain "from breakdown" marker - doesn't recurse further
def _lot_origin(session: Session, lot: Lot):
    if lot.delivery_id is not None:
        delivery = session.get(Delivery, lot.delivery_id)
        supplier = session.get(Supplier, delivery.supplier_id)
        return (supplier.name, delivery.date)
    return ("from breakdown", None)


# a breakdown-derived lot can trace back to several source lots at once (FEFO
# can span multiple), so its origin is only well-defined when they all agree -
# otherwise it's shown as "Multiple" rather than picking one arbitrarily
def _breakdown_lot_origin(session: Session, breakdown_event_id: int):
    sources = session.exec(
        select(BreakdownEventSource).where(
            BreakdownEventSource.breakdown_event_id == breakdown_event_id
        )
    ).all()
    origins = set()
    for source in sources:
        source_lot = session.get(Lot, source.source_lot_id)
        origins.add(_lot_origin(session, source_lot))
    if len(origins) == 1:
        return next(iter(origins))
    return ("Multiple", "Multiple")


# lists active lots for the stock page, each with its product and resolved
# supplier/delivery-date display (breakdown-derived lots have no Delivery of
# their own, so their origin is traced through their source lots instead)
def list_lots_with_context(session: Session):
    lots = session.exec(select(Lot).where(Lot.active == True)).all()
    rows = []
    for lot in lots:
        product = session.get(Product, lot.product_id)
        if lot.delivery_id is not None:
            supplier_name, delivery_date = _lot_origin(session, lot)
        else:
            supplier_name, delivery_date = _breakdown_lot_origin(
                session, lot.breakdown_event_id
            )
        rows.append(
            {
                "lot": lot,
                "product": product,
                "supplier_name": supplier_name,
                "delivery_date": delivery_date,
            }
        )
    return rows


# sums quantity_on_hand per product across all its active, non-expired lots -
# a lot past its expiration_date is excluded here the same way FEFO excludes it
def list_stock_summary(session: Session, today: date_ | None = None):
    if today is None:
        today = date_.today()
    query = (
        select(
            Product.id,
            Product.name,
            func.sum(Lot.quantity_on_hand).label("total_quantity"),
        )
        .join(Product, Lot.product_id == Product.id)
        .where(Lot.active == True, Lot.expiration_date >= today)
        .group_by(Product.id, Product.name)
        .order_by(Product.name)
    )
    return session.exec(query).all()
