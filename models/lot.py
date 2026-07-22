from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class Lot(SQLModel, table=True):
    __tablename__ = "lots"

    id: Optional[int] = Field(default=None, primary_key=True)
    delivery_id: int = Field(foreign_key="deliveries.id")
    item_name: str = Field(max_length=255)
    original_quantity: Decimal
    quantity_on_hand: Decimal
    active: bool = Field(default=True)
