from datetime import date as date_
from decimal import Decimal

from sqlmodel import Session, select

from models import Delivery
from services.delivery_intake import create_delivery_with_lot


def create_delivery(
    session: Session,
    supplier_id: int,
    delivery_date: date_,
    description: str,
    weight_received: Decimal,
) -> Delivery:
    return create_delivery_with_lot(
        session,
        supplier_id=supplier_id,
        delivery_date=delivery_date,
        description=description,
        weight_received=weight_received,
    )


def list_deliveries(session: Session) -> list[Delivery]:
    return session.exec(select(Delivery).where(Delivery.active == True)).all()


def get_delivery(session: Session, delivery_id: int) -> Delivery | None:
    return session.get(Delivery, delivery_id)


def update_delivery(
    session: Session,
    delivery_id: int,
    supplier_id: int,
    delivery_date: date_,
    description: str,
    weight_received: Decimal,
) -> Delivery:
    delivery = session.get(Delivery, delivery_id)
    delivery.supplier_id = supplier_id
    delivery.date = delivery_date
    delivery.description = description
    delivery.weight_received = weight_received
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def archive_delivery(session: Session, delivery_id: int) -> Delivery:
    delivery = session.get(Delivery, delivery_id)
    delivery.active = False
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery
