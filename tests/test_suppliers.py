from services.suppliers import (
    archive_supplier,
    create_supplier,
    list_suppliers,
    update_supplier,
)


def test_create_supplier(session):
    supplier = create_supplier(
        session,
        name="Acme Meats",
        contact_email="acme@example.com",
        contact_number="01234567890",
    )

    assert supplier.id is not None
    assert supplier.name == "Acme Meats"
    assert supplier.active is True


def test_list_suppliers_returns_only_active(session):
    active = create_supplier(
        session, name="Active Co", contact_email="a@example.com", contact_number="01111111111"
    )
    inactive = create_supplier(
        session, name="Inactive Co", contact_email="i@example.com", contact_number="02222222222"
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    suppliers = list_suppliers(session)

    assert active in suppliers
    assert inactive not in suppliers


def test_update_supplier(session):
    supplier = create_supplier(
        session, name="Acme Meats", contact_email="acme@example.com", contact_number="01234567890"
    )

    updated = update_supplier(
        session,
        supplier.id,
        name="Acme Meats Ltd",
        contact_email="new@example.com",
        contact_number="09999999999",
    )

    assert updated.id == supplier.id
    assert updated.name == "Acme Meats Ltd"
    assert updated.contact_email == "new@example.com"
    assert updated.contact_number == "09999999999"


def test_archive_supplier(session):
    supplier = create_supplier(
        session, name="Acme Meats", contact_email="acme@example.com", contact_number="01234567890"
    )

    archived = archive_supplier(session, supplier.id)

    assert archived.active is False
    assert archived not in list_suppliers(session)
