from datetime import date as date_
from decimal import Decimal

from sqlmodel import Session, select

from models import Lot


# raised when a product doesn't have enough non-expired stock to cover a
# requested breakdown amount - callers should reject the whole breakdown,
# not fulfill it partially
class InsufficientStockError(Exception):
    def __init__(self, product_id: int, requested: Decimal, available: Decimal):
        self.product_id = product_id
        self.requested = requested
        self.available = available
        super().__init__(
            f"product {product_id}: requested {requested}kg, only {available}kg "
            "of non-expired stock available"
        )


# picks which lot(s) to draw a requested quantity from, oldest-expiring first
# (FEFO). as_of controls the expiry cutoff - pass the breakdown's own date so a
# backdated/future-dated breakdown reflects what was actually true on that date
def resolve_fefo_sources(
    session: Session,
    product_id: int,
    requested_quantity: Decimal,
    as_of: date_ | None = None,
) -> list[tuple[Lot, Decimal]]:
    if as_of is None:
        as_of = date_.today()

    eligible_lots = session.exec(
        select(Lot)
        .where(
            Lot.product_id == product_id,
            Lot.active == True,
            Lot.quantity_on_hand > 0,
            Lot.expiration_date >= as_of,
        )
        .order_by(Lot.expiration_date.asc())
    ).all()

    total_available = sum(
        (lot.quantity_on_hand for lot in eligible_lots), Decimal(0)
    )
    if total_available < requested_quantity:
        raise InsufficientStockError(product_id, requested_quantity, total_available)

    # validated above that there's enough in total, so this loop always
    # covers requested_quantity exactly before running out of lots
    sources: list[tuple[Lot, Decimal]] = []
    remaining = requested_quantity
    for lot in eligible_lots:
        if remaining <= 0:
            break
        take = min(lot.quantity_on_hand, remaining)
        sources.append((lot, take))
        remaining -= take

    return sources
