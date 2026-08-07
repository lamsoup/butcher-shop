from datetime import date as date_
from decimal import Decimal
from typing import TypedDict

from sqlmodel import Session, select

from models import BreakdownEvent, BreakdownEventSource, Lot, Product
from services.fefo import resolve_fefo_sources
from services.lots import create_lot


class OutputItem(TypedDict):
    product_id: int
    weight: Decimal
    expiration_date: date_


# resolves FEFO sources, draws them down, and creates the output lots, all as
# one transaction - if FEFO can't cover the requested amount this raises
# InsufficientStockError before anything is written
def create_breakdown_event(
    session: Session,
    breakdown_date: date_,
    product_id: int,
    requested_quantity: Decimal,
    output_items: list[OutputItem],
) -> BreakdownEvent:
    sources = resolve_fefo_sources(
        session, product_id, requested_quantity, as_of=breakdown_date
    )

    event = BreakdownEvent(date=breakdown_date)
    session.add(event)
    session.flush()  # need event.id for the source/output rows below

    for lot, quantity_taken in sources:
        session.add(
            BreakdownEventSource(
                breakdown_event_id=event.id,
                source_lot_id=lot.id,
                quantity_taken=quantity_taken,
            )
        )
        # partial draw-down: only reduce by what was taken, remainder stays sellable
        lot.quantity_on_hand -= quantity_taken
        session.add(lot)

    for item in output_items:
        create_lot(
            session,
            product_id=item["product_id"],
            expiration_date=item["expiration_date"],
            original_quantity=item["weight"],
            breakdown_event_id=event.id,
            commit=False,
        )

    session.commit()
    session.refresh(event)
    return event


# lists breakdown events with the input product, requested/used quantity, and
# waste (used minus output weights) computed at view time - one query per event
# rather than a single big join, since output lots aren't a fixed shape
def list_breakdown_events_with_context(session: Session):
    events = session.exec(
        select(BreakdownEvent).order_by(BreakdownEvent.date.desc())
    ).all()

    rows = []
    for event in events:
        sources = session.exec(
            select(BreakdownEventSource).where(
                BreakdownEventSource.breakdown_event_id == event.id
            )
        ).all()
        quantity_used = sum(
            (source.quantity_taken for source in sources), Decimal(0)
        )
        input_product = None
        if sources:
            first_source_lot = session.get(Lot, sources[0].source_lot_id)
            input_product = session.get(Product, first_source_lot.product_id)

        output_lots = session.exec(
            select(Lot).where(Lot.breakdown_event_id == event.id)
        ).all()
        output_total = sum(
            (lot.original_quantity for lot in output_lots), Decimal(0)
        )

        rows.append(
            {
                "event": event,
                "input_product": input_product,
                "quantity_used": quantity_used,
                "waste": quantity_used - output_total,
            }
        )
    return rows
