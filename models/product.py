from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


class ProductType(str, Enum):
    BEEF = "BEEF"
    CHICKEN = "CHICKEN"
    PORK = "PORK"
    LAMB = "LAMB"
    OTHER_MEAT = "OTHER MEAT"
    BACON_SAUSAGES = "BACON/SAUSAGES"
    MISC = "MISC"


# canonical identity for a sellable item, referenced by Delivery and Lot
class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=255)
    product_code: int = Field(unique=True)  # the shop's own code, entered manually
    product_type: ProductType
    default_shelf_life_days: int  # pre-fills a new Lot's expiration_date at intake
    active: bool = Field(default=True)
