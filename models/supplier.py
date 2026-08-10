from typing import Optional

from sqlmodel import Field, SQLModel


# a supplier the shop buys from, deliveries link back to one of these
class Supplier(SQLModel, table=True):
    __tablename__ = "suppliers"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    contact_email: str = Field(max_length=100)
    contact_number: str = Field(max_length=20)
    active: bool = Field(default=True)
