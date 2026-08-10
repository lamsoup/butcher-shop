from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


# one batch of stock, traced back to either a Delivery or a BreakdownEvent
# (exactly one of delivery_id/breakdown_event_id is set, enforced in create_lot)
class Lot(SQLModel, table=True):
    __tablename__ = "lots"

    id: Optional[int] = Field(default=None, primary_key=True)
    delivery_id: Optional[int] = Field(default=None, foreign_key="deliveries.id")
    breakdown_event_id: Optional[int] = Field(
        default=None, foreign_key="breakdown_events.id"
    )
    product_id: int = Field(foreign_key="products.id")
    expiration_date: date_
    original_quantity: Decimal  # set once at creation, never changed after
    quantity_on_hand: Decimal  # decreases as stock is used/sold
    active: bool = Field(default=True)
