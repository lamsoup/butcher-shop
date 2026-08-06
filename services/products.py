from sqlmodel import Session, select

from models import Product, ProductType


# creates a new product
def create_product(
    session: Session,
    name: str,
    product_code: int,
    product_type: ProductType,
    default_shelf_life_days: int,
) -> Product:
    product = Product(
        name=name,
        product_code=product_code,
        product_type=product_type,
        default_shelf_life_days=default_shelf_life_days,
    )
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


# lists active products only
def list_products(session: Session) -> list[Product]:
    return session.exec(select(Product).where(Product.active == True)).all()


def get_product(session: Session, product_id: int) -> Product | None:
    return session.get(Product, product_id)


# overwrites a product's fields in place
def update_product(
    session: Session,
    product_id: int,
    name: str,
    product_code: int,
    product_type: ProductType,
    default_shelf_life_days: int,
) -> Product:
    product = session.get(Product, product_id)
    product.name = name
    product.product_code = product_code
    product.product_type = product_type
    product.default_shelf_life_days = default_shelf_life_days
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


# soft-delete only, never remove a product row outright
def archive_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    product.active = False
    session.add(product)
    session.commit()
    session.refresh(product)
    return product
