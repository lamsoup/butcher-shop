from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Session, select

from models import Delivery, Lot, Product, Supplier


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


# lists active lots along with their delivery, supplier, and product for the stock page
def list_lots_with_context(session: Session):
    # two-hop join to reach Supplier, since Lot only stores delivery_id
    query = (
        select(Lot, Delivery, Supplier, Product)
        .join(Delivery, Lot.delivery_id == Delivery.id)
        .join(Supplier, Delivery.supplier_id == Supplier.id)
        .join(Product, Lot.product_id == Product.id)
        .where(Lot.active == True)
    )
    return session.exec(query).all()
