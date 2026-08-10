from models import ProductType
from services.products import (
    archive_product,
    create_product,
    list_products,
    update_product,
)


def test_create_product(session):
    product = create_product(
        session,
        name="Chicken Breast",
        product_code=1001,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=5,
    )

    assert product.id is not None
    assert product.name == "Chicken Breast"
    assert product.product_type == ProductType.CHICKEN
    assert product.default_shelf_life_days == 5
    assert product.active is True


def test_list_products_returns_only_active(session):
    active = create_product(
        session,
        name="Active Product",
        product_code=1002,
        product_type=ProductType.BEEF,
        default_shelf_life_days=7,
    )
    inactive = create_product(
        session,
        name="Inactive Product",
        product_code=1003,
        product_type=ProductType.PORK,
        default_shelf_life_days=7,
    )
    inactive.active = False
    session.add(inactive)
    session.commit()

    products = list_products(session)

    assert active in products
    assert inactive not in products


def test_update_product(session):
    product = create_product(
        session,
        name="Chicken Breast",
        product_code=1004,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=5,
    )

    updated = update_product(
        session,
        product.id,
        name="Chicken Thigh",
        product_code=1005,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=6,
    )

    assert updated.id == product.id
    assert updated.name == "Chicken Thigh"
    assert updated.product_code == 1005
    assert updated.default_shelf_life_days == 6


def test_archive_product(session):
    product = create_product(
        session,
        name="Chicken Breast",
        product_code=1006,
        product_type=ProductType.CHICKEN,
        default_shelf_life_days=5,
    )

    archived = archive_product(session, product.id)

    assert archived.active is False
    assert archived not in list_products(session)
