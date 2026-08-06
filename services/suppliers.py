from sqlmodel import Session, select

from models import Supplier


# creates a new supplier
def create_supplier(
    session: Session, name: str, contact_email: str, contact_number: str
) -> Supplier:
    supplier = Supplier(
        name=name, contact_email=contact_email, contact_number=contact_number
    )
    session.add(supplier)
    session.commit()
    session.refresh(supplier)
    return supplier


# lists active suppliers only
def list_suppliers(session: Session) -> list[Supplier]:
    return session.exec(select(Supplier).where(Supplier.active == True)).all()


def get_supplier(session: Session, supplier_id: int) -> Supplier | None:
    return session.get(Supplier, supplier_id)


# overwrites a supplier's fields in place
def update_supplier(
    session: Session,
    supplier_id: int,
    name: str,
    contact_email: str,
    contact_number: str,
) -> Supplier:
    supplier = session.get(Supplier, supplier_id)
    supplier.name = name
    supplier.contact_email = contact_email
    supplier.contact_number = contact_number
    session.add(supplier)
    session.commit()
    session.refresh(supplier)
    return supplier


# soft-delete only, never remove a supplier row outright
def archive_supplier(session: Session, supplier_id: int) -> Supplier:
    supplier = session.get(Supplier, supplier_id)
    supplier.active = False
    session.add(supplier)
    session.commit()
    session.refresh(supplier)
    return supplier
