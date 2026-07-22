from decimal import Decimal

from sqlmodel import Session, select

from models import Delivery, Lot, Supplier


def create_lot(
    session: Session,
    delivery_id: int,
    item_name: str,
    original_quantity: Decimal,
    commit: bool = True,
) -> Lot:
    lot = Lot(
        delivery_id=delivery_id,
        item_name=item_name,
        original_quantity=original_quantity,
        quantity_on_hand=original_quantity,
    )
    session.add(lot)
    if commit:
        session.commit()
        session.refresh(lot)
    else:
        session.flush()
    return lot


def list_lots(
    session: Session,
    delivery_id: int | None = None,
    supplier_id: int | None = None,
) -> list[Lot]:
    query = select(Lot).where(Lot.active == True)
    if delivery_id is not None:
        query = query.where(Lot.delivery_id == delivery_id)
    if supplier_id is not None:
        query = query.join(Delivery, Lot.delivery_id == Delivery.id).where(
            Delivery.supplier_id == supplier_id
        )
    return session.exec(query).all()


def list_lots_with_context(session: Session):
    query = (
        select(Lot, Delivery, Supplier)
        .join(Delivery, Lot.delivery_id == Delivery.id)
        .join(Supplier, Delivery.supplier_id == Supplier.id)
        .where(Lot.active == True)
    )
    return session.exec(query).all()
