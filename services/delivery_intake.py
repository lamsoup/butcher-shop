from datetime import date as date_
from decimal import Decimal

from sqlmodel import Session

from models import Delivery
from services.lots import create_lot


def create_delivery_with_lot(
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
    session.flush()

    create_lot(
        session,
        delivery_id=delivery.id,
        item_name=description,
        original_quantity=weight_received,
        commit=False,
    )

    session.commit()
    session.refresh(delivery)
    return delivery
