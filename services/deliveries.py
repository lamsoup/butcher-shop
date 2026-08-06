from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Session, select

from models import Delivery, Product, Supplier
from services.delivery_intake import create_delivery_with_lot


# creates a delivery and its paired lot together, see delivery_intake for the transaction
def create_delivery(
    session: Session,
    supplier_id: int,
    product_id: int,
    delivery_date: date_,
    description: Optional[str],
    weight_received: Decimal,
    expiration_date: date_,
) -> Delivery:
    return create_delivery_with_lot(
        session,
        supplier_id=supplier_id,
        product_id=product_id,
        delivery_date=delivery_date,
        description=description,
        weight_received=weight_received,
        expiration_date=expiration_date,
    )


# lists active deliveries, raw rows only (no supplier/product names)
def list_deliveries(session: Session) -> list[Delivery]:
    return session.exec(select(Delivery).where(Delivery.active == True)).all()


# lists active deliveries with supplier and product joined in for display
def list_deliveries_with_context(session: Session):
    query = (
        select(Delivery, Supplier, Product)
        .join(Supplier, Delivery.supplier_id == Supplier.id)
        .join(Product, Delivery.product_id == Product.id)
        .where(Delivery.active == True)
    )
    return session.exec(query).all()


def get_delivery(session: Session, delivery_id: int) -> Delivery | None:
    return session.get(Delivery, delivery_id)


# overwrites a delivery's fields in place; does not touch its already-created lot
def update_delivery(
    session: Session,
    delivery_id: int,
    supplier_id: int,
    product_id: int,
    delivery_date: date_,
    description: Optional[str],
    weight_received: Decimal,
) -> Delivery:
    delivery = session.get(Delivery, delivery_id)
    delivery.supplier_id = supplier_id
    delivery.product_id = product_id
    delivery.date = delivery_date
    delivery.description = description
    delivery.weight_received = weight_received
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


# soft-delete only, never remove a delivery row outright
def archive_delivery(session: Session, delivery_id: int) -> Delivery:
    delivery = session.get(Delivery, delivery_id)
    delivery.active = False
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery
