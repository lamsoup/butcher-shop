from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


# one delivery visit item: a supplier dropping off a given weight of a product
class Delivery(SQLModel, table=True):
    __tablename__ = "deliveries"

    id: Optional[int] = Field(default=None, primary_key=True)
    supplier_id: int = Field(foreign_key="suppliers.id")
    product_id: int = Field(foreign_key="products.id")
    date: date_
    description: Optional[str] = Field(default=None, max_length=255)  # optional note, e.g. "extra lean"
    weight_received: Decimal
    active: bool = Field(default=True)  # soft-delete flag, never hard-deleted
