from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


# one source lot drawn from for a BreakdownEvent, quantity_taken kg from that lot
# a breakdown can span multiple lots if one alone doesn't cover the amount requested
class BreakdownEventSource(SQLModel, table=True):
    __tablename__ = "breakdown_event_sources"

    id: Optional[int] = Field(default=None, primary_key=True)
    breakdown_event_id: int = Field(foreign_key="breakdown_events.id")
    source_lot_id: int = Field(foreign_key="lots.id")
    quantity_taken: Decimal
