from services.suppliers import create_supplier, list_suppliers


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
