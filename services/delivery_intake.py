from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Session

from models import Delivery
from services.lots import create_lot


def create_delivery_with_lot(
    session: Session,
    supplier_id: int,
    product_id: int,
    delivery_date: date_,
    description: Optional[str],
    weight_received: Decimal,
    expiration_date: date_,
) -> Delivery:
    delivery = Delivery(
        supplier_id=supplier_id,
        product_id=product_id,
        date=delivery_date,
        description=description,
        weight_received=weight_received,
    )
    session.add(delivery)
    session.flush()

    create_lot(
        session,
        delivery_id=delivery.id,
        product_id=product_id,
        expiration_date=expiration_date,
        original_quantity=weight_received,
        commit=False,
    )

    session.commit()
    session.refresh(delivery)
    return delivery
