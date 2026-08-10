from datetime import date as date_
from typing import Optional

from sqlmodel import Field, SQLModel


# one breakdown: some quantity of a product drawn down via FEFO and turned into
# one or more output lots, see BreakdownEventSource for which lots it drew from
class BreakdownEvent(SQLModel, table=True):
    __tablename__ = "breakdown_events"

    id: Optional[int] = Field(default=None, primary_key=True)
    date: date_
