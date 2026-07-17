from sqlmodel import Session, select

from models import Supplier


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


def list_suppliers(session: Session) -> list[Supplier]:
    return session.exec(select(Supplier).where(Supplier.active == True)).all()
