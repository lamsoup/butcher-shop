from datetime import date as date_
from decimal import Decimal

from sqlmodel import Session, select

from models import Delivery


def create_delivery(
    session: Session,
    supplier_id: int,
    delivery_date: date_,
    description: str,
    weight_received: Decimal,
) -> Delivery:
    delivery = Delivery(
        supplier_id=supplier_id,
        date=delivery_date,
        description=description,
        weight_received=weight_received,
    )
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return delivery


def list_deliveries(session: Session) -> list[Delivery]:
    return session.exec(select(Delivery).where(Delivery.active == True)).all()
