from datetime import date as date_
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class Delivery(SQLModel, table=True):
    __tablename__ = "deliveries"

    id: Optional[int] = Field(default=None, primary_key=True)
    supplier_id: int = Field(foreign_key="suppliers.id")
    product_id: int = Field(foreign_key="products.id")
    date: date_
    description: Optional[str] = Field(default=None, max_length=255)
    weight_received: Decimal
    active: bool = Field(default=True)
